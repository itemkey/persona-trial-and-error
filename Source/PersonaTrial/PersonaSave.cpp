#include "PersonaSave.h"
#include "PersonaHeistVehicle.h"
#include "PersonaHeists.h"
#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaBattle.h"
#include "PersonaCharacter.h"
#include "PersonaInteraction.h"
#include "PersonaAttributes.h"
#include "PersonaAI.h"
#include "PersonaLoot.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Misc/CoreDelegates.h"

namespace
{
FString MapPath(UWorld* World) { return TEXT("/Game/Persona/Maps/") + UGameplayStatics::GetCurrentLevelName(World, true); }
bool PlayMap(const FString& Map) { return Map == TEXT("/Game/Persona/Maps/L_Hub") || Map == TEXT("/Game/Persona/Maps/L_TestChamber"); }
FPersonaSubjectRecord Capture(APersonaCharacter* C)
{
    FPersonaSubjectRecord R;
    if (C->PersistentId.IsEmpty()) C->PersistentId = FGuid::NewGuid().ToString(EGuidFormats::Digits);
    R.Id = C->PersistentId; R.NPC = C->bNPC; R.Transform = C->GetActorTransform(); R.Velocity = C->GetVelocity();
    R.Ready = C->SavedReady; R.Name = C->SavedPlayerName;
    R.View = C->GetBaseAimRotation(); R.Crouched = C->bIsCrouched; R.Sprinting = C->bSprinting;
    R.Movement = C->GetCharacterMovement()->MovementMode;
    R.Water=C->Water; R.DryCollapse=C->bDryCollapse; R.Health = C->GetVitals()->GetHealth(); R.Stamina = C->GetVitals()->GetStamina(); R.Hunger = C->GetVitals()->GetHunger(); R.Team = C->SavedTeam;
    R.MaxHealth=C->GetVitals()->GetMaxHealth(); R.DamageScale=C->DamageScale; R.Dead=C->bDead; R.Spectator=C->bSpectator; R.Transit=C->bTransit; R.Loot=C->Loot->Items;
    R.LegImpairmentRemaining=FMath::Max(0.f,C->LegImpairedUntil-C->ServerTime());
    R.ImpairmentImmunityRemaining=FMath::Max(0.f,C->ImpairmentImmuneUntil-C->ServerTime());
    if(C->bDead) { R.CorpsePose=C->CorpsePose.IsEmpty() ? C->CaptureCorpsePose() : C->CorpsePose; R.CorpseMesh=C->GetMesh()->GetComponentTransform(); R.CorpseMoving=C->CorpsePose.IsEmpty(); if(R.CorpseMoving) R.BodyMotion=C->CaptureBodyMotion(); }
    if (auto P = C->GetPlayerState<APersonaPlayerState>()) { R.Team = P->Team; R.Ready = P->bReady; R.Name = P->GetPlayerName(); }
    R.SelectedSlot = C->Interaction->SelectedSlot;
    for (auto Item : C->Interaction->Slots)
    {
        FPersonaInventoryRecord Slot;
        if (Item) Slot=UPersonaLoot::Capture(Item);
        R.Inventory.Add(Slot);
    }
    if (auto AI = Cast<APersonaAIController>(C->GetController())) AI->CaptureState(R);
    return R;
}
void RestoreInventory(APersonaCharacter* C, const FPersonaSubjectRecord& R)
{
    C->Interaction->SelectedSlot = FMath::Clamp(R.SelectedSlot,0,PersonaInventory::SlotCount-1);
    for (int32 I=0; I<FMath::Min(PersonaInventory::SlotCount,R.Inventory.Num()); ++I)
    {
        const auto& Slot=R.Inventory[I]; if (Slot.ActorClass.IsEmpty()) continue;
        UClass* Class=LoadClass<APersonaProp>(nullptr,*Slot.ActorClass); if (!Class) continue;
        auto Item=C->GetWorld()->SpawnActorDeferred<APersonaProp>(Class,C->GetActorTransform(),C,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Item) continue;
        Item->Definition=Slot.Definition.IsEmpty() ? nullptr : LoadObject<UPersonaItemDefinition>(nullptr,*Slot.Definition);
        Item->Quantity=FMath::Clamp(Slot.Quantity,1,Item->StackLimit());
        UPersonaLoot::RestoreContainer(Item,Slot.ContainerState);
        Item->WeaponState=Slot.Weapon; if(!Slot.Id.IsEmpty()) Item->PersistentItemId=Slot.Id;
        Item->Holder=C; Item->bStowed=I!=C->Interaction->SelectedSlot;
        Item->FinishSpawning(C->GetActorTransform()); C->Interaction->Slots[I]=Item;
    }
    C->Interaction->RefreshEquipped();
}

void Apply(APersonaCharacter* C, const FPersonaSubjectRecord& R)
{
    C->Water=R.Water; C->bDryCollapse=R.DryCollapse; C->PersistentId = R.Id; C->SavedTeam = R.Team; C->SetMaxHealth(R.MaxHealth); C->SetVitals(R.Health,R.Stamina,R.Hunger);
    C->DamageScale=R.DamageScale; C->bDead=R.Dead; C->bSpectator=R.Spectator; C->bTransit=R.Transit; C->Loot->Items=R.Loot;
    C->LegImpairedUntil=C->ServerTime()+R.LegImpairmentRemaining;
    C->ImpairmentImmuneUntil=C->ServerTime()+R.ImpairmentImmunityRemaining;
    C->CancelMeleeAttack();
    C->OfflineView = R.View;
    C->SavedReady = R.Ready; C->SavedPlayerName = R.Name;
    C->bSprinting = R.Sprinting; C->OnRep_Sprinting();
    C->GetCharacterMovement()->SetMovementMode(R.Movement==MOVE_Custom ? MOVE_Falling : static_cast<EMovementMode>(R.Movement));
    C->GetCharacterMovement()->bWantsToCrouch = R.Crouched;
    if (R.Crouched) C->GetCharacterMovement()->Crouch(false); else C->GetCharacterMovement()->UnCrouch(false);
    C->SetActorTransform(R.Transform, false, nullptr, ETeleportType::TeleportPhysics);
    C->GetCharacterMovement()->Velocity = R.Velocity;
    if (C->Controller) { C->Controller->SetControlRotation(R.View); if (auto PC = Cast<APlayerController>(C->Controller)) PC->ClientSetRotation(R.View,true); }
    if (auto P = C->GetPlayerState<APersonaPlayerState>()) { P->Team = R.Team; P->bReady = R.Ready; }
    if(R.Dead) { C->CorpsePose=R.CorpsePose; C->CorpseMeshTransform=R.CorpseMesh; C->OnRep_Dead(); C->OnRep_Corpse(); if(R.CorpseMoving) C->RestoreBodyMotion(R.BodyMotion); }
    if(R.Transit || R.Spectator) C->OnRep_Transit();
}
}
void UPersonaSaveSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    TearDownHandle = FWorldDelegates::OnWorldBeginTearDown.AddUObject(this, &ThisClass::WorldTearingDown);
}
void UPersonaSaveSubsystem::WorldTearingDown(UWorld* World)
{
    // Runs before controllers, held items and GAS owners are destroyed (also Alt+F4 / PIE stop).
    if (World == GetWorld()) { SaveWorld(); bTravel = true; }
}
void UPersonaSaveSubsystem::Deinitialize() { FWorldDelegates::OnWorldBeginTearDown.Remove(TearDownHandle); Super::Deinitialize(); }
FString UPersonaSaveSubsystem::Directory() const
{
    FString Diagnostic;
    if (FParse::Value(FCommandLine::Get(),TEXT("PersonaDiagnostics="),Diagnostic))
        return FPaths::ProjectSavedDir() / TEXT("SaveGames/Validation/Sectors");
    return FPaths::ProjectSavedDir() / TEXT("SaveGames/Sectors");
}
FString UPersonaSaveSubsystem::LocalIdentity()
{
    if (!ProfileId.IsEmpty()) return ProfileId;
    FString Profile;
    if (!FParse::Value(FCommandLine::Get(), TEXT("PersonaProfile="), Profile)) FParse::Value(FCommandLine::Get(), TEXT("PersonaDiagnostics="), Profile);
    Profile = FPaths::MakeValidFileName(Profile.Left(32));
    const FString Path = FPaths::ProjectSavedDir() / (TEXT("PersonaProfile") + Profile + TEXT(".txt"));
    FGuid Guid;
    if (!FFileHelper::LoadFileToString(ProfileId, *Path) || !FGuid::ParseExact(ProfileId, EGuidFormats::Digits, Guid))
    {
        ProfileId = FGuid::NewGuid().ToString(EGuidFormats::Digits);
        IFileManager::Get().MakeDirectory(*FPaths::ProjectSavedDir(), true);
        FFileHelper::SaveStringToFile(ProfileId, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    return ProfileId;
}
FString UPersonaLocalPlayer::GetGameLoginOptions() const
{
    return Super::GetGameLoginOptions() + TEXT("?PersonaId=") + GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->LocalIdentity();
}
UPersonaSectorSave* UPersonaSaveSubsystem::Read(const FString& Path)
{
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.Num() > 32*1024*1024) return nullptr;
    auto Save = Cast<UPersonaSectorSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
    FGuid Guid;
    return Save && Save->Version>=1 && Save->Version<=9 && PlayMap(Save->CurrentMap) && FGuid::ParseExact(Save->Slot, EGuidFormats::Digits, Guid) ? Save : nullptr;
}
TArray<UPersonaSectorSave*> UPersonaSaveSubsystem::ListSectors()
{
    Listed.Reset(); TArray<FString> Files; TArray<UPersonaSectorSave*> Result;
    IFileManager::Get().FindFiles(Files, *(Directory()/TEXT("*.sav")), true, false);
    for (const FString& File : Files)
    {
        auto S = Read(Directory()/File); if (!S) S = Read((Directory()/File)+TEXT(".bak"));
        if (S) { Listed.Add(S); Result.Add(S); }
    }
    Result.Sort([](const UPersonaSectorSave& A, const UPersonaSectorSave& B) { return A.Updated > B.Updated; });
    return Result;
}
bool UPersonaSaveSubsystem::Write()
{
    TArray<uint8> Bytes;
    if (!Active || !UGameplayStatics::SaveGameToMemory(Active, Bytes)) return false;
    IFileManager::Get().MakeDirectory(*Directory(), true);
    const FString Path = Directory()/(Active->Slot + TEXT(".sav")), Temp = Path + TEXT(".tmp"), Backup = Path + TEXT(".bak");
    if (!FFileHelper::SaveArrayToFile(Bytes,*Temp) || !Read(Temp)) { LastError = TEXT("Не удалось записать сектор. Проверьте свободное место на диске."); return false; }
    if (IFileManager::Get().FileExists(*Path) && Read(Path) && IFileManager::Get().Copy(*Backup,*Path,true,true) != COPY_OK)
    { LastError = TEXT("Не удалось создать резервную копию сектора."); return false; }
    if (!IFileManager::Get().Move(*Path,*Temp,true,true)) { LastError = TEXT("Не удалось заменить файл сектора."); return false; }
    LastError.Reset(); return true;
}
bool UPersonaSaveSubsystem::NewSector(bool Teams)
{
    Active = NewObject<UPersonaSectorSave>(this); Active->Slot = FGuid::NewGuid().ToString(EGuidFormats::Digits);
    Active->Version=9;
    Active->Updated = FDateTime::UtcNow(); Active->Teams = Teams;
    Active->Title = TEXT("Сектор ") + FDateTime::Now().ToString(TEXT("%d.%m.%Y / %H:%M:%S"));
    bTravel = false; return Write();
}
bool UPersonaSaveSubsystem::SelectSector(const FString& Slot)
{
    FGuid Guid; if (!FGuid::ParseExact(Slot, EGuidFormats::Digits, Guid)) return false;
    const FString Path = Directory()/(Slot+TEXT(".sav"));
    auto S = Read(Path); if (!S) S = Read(Path+TEXT(".bak"));
    if (!S) { LastError = TEXT("Сектор повреждён или создан несовместимой версией."); return false; }
    if(S->Version<9) { auto Fresh=NewObject<UPersonaSectorSave>(this); Fresh->Slot=S->Slot; Fresh->Title=S->Title; Fresh->Version=9; Fresh->Updated=FDateTime::UtcNow(); Active=Fresh; bTravel=false; return Write(); }
    if(S->Version<3)
    {
        const FString Backup=Path+TEXT(".pre04");
        if(!IFileManager::Get().FileExists(*Backup) && IFileManager::Get().Copy(*Backup,*Path)!=COPY_OK)
        { LastError=TEXT("Не удалось создать резервную копию старого сектора. Миграция отменена."); return false; }
        FPersonaMapRecord Hub; Hub.Map=TEXT("/Game/Persona/Maps/L_Hub"); Hub.InventoryFormat=3;
        FPersonaHubRecord Storage; Storage.Id=TEXT("MigrationStorage"); Storage.Definition=TEXT("/Game/Persona/Hub/DA_HUB_Chest_01.DA_HUB_Chest_01"); Storage.Transform=FTransform(FVector(500,1100,1)); Storage.Capacity=1024;
        for(const auto& M:S->Maps) for(const auto& P:M.Props)
        {
            FPersonaInventoryRecord R; R.ActorClass=P.ActorClass.IsEmpty() ? APersonaProp::StaticClass()->GetPathName() : P.ActorClass;
            R.Definition=P.Definition; R.Id=P.Id; R.Quantity=P.Quantity; R.Weapon=P.Weapon;
            if(P.Holder.IsEmpty()) Storage.Items.Add(R);
            else if(M.InventoryFormat<2)
            {
                auto Owner=S->Players.FindByPredicate([&](const auto& Player){return Player.Id==P.Holder;});
                if(Owner && Owner->Inventory.Num()<3) Owner->Inventory.Add(R); else Storage.Items.Add(R);
            }
        }
        int32 Index=0; for(auto& P:S->Players) { P.Transform=FTransform(FRotator(0,-90,0),FVector(-180+Index++*120,1100,100)); P.View=FRotator(0,-90,0); P.Velocity=FVector::ZeroVector; P.Health=100; P.Movement=1; P.Crouched=false; Hub.Subjects.Add(P); }
        Hub.Hub.Add(Storage); S->Maps={Hub}; S->CurrentMap=Hub.Map; S->Version=3;
    }
    if(S->Version<4)
    {
        const FString Backup=Path+TEXT(".pre05");
        if(!IFileManager::Get().FileExists(*Backup) && IFileManager::Get().Copy(*Backup,*Path)!=COPY_OK)
        { LastError=TEXT("Не удалось создать резервную копию сектора."); return false; }
        S->Run.DifficultyPlayers=FMath::Clamp(S->Run.Participants.Num(),1,4);
        // Existing live waves keep their saved population and crate contents.
        S->Run.PendingNPC=0; S->Run.ReinforcementRemaining=0; S->Version=4;
    }
    if(S->Version<5)
    {
        const FString Backup=Path+TEXT(".pre06");
        if(!IFileManager::Get().FileExists(*Backup) && IFileManager::Get().Copy(*Backup,*Path)!=COPY_OK)
        { LastError=TEXT("Не удалось создать резервную копию сектора."); return false; }
        // Compartment IDs are resolved from the loaded definitions on restore.
        S->Version=5;
    }
    if(S->Version<6)
    {
        const FString Backup=Path+TEXT(".pre-interaction-fixes");
        if(!IFileManager::Get().FileExists(*Backup))
        {
            // Back up the successfully decoded save, including .bak recovery.
            TArray<uint8> Bytes;
            const FString Source=Read(Path) ? Path : Path+TEXT(".bak");
            if(!FFileHelper::LoadFileToArray(Bytes,*Source) || !FFileHelper::SaveArrayToFile(Bytes,*Backup))
            { LastError=TEXT("Не удалось создать резервную копию сектора."); return false; }
        }
        const auto Decoration=[](const auto& Item)
        {
            const FString Name=FPackageName::ObjectPathToObjectName(Item.Definition);
            return Name==TEXT("DA_HUB_Hammer") || Name==TEXT("DA_HUB_Wrench") || Name==TEXT("DA_HUB_Toolbox");
        };
        const auto CleanPlayer=[&](FPersonaSubjectRecord& Player)
        {
            // Keep hotbar indices stable when removing obsolete decorations.
            for(auto& Slot:Player.Inventory) if(Decoration(Slot)) Slot=FPersonaInventoryRecord();
            Player.Loot.RemoveAll(Decoration);
        };
        for(auto& Player:S->Players) CleanPlayer(Player);
        for(auto& Map:S->Maps)
        {
            Map.Props.RemoveAll(Decoration);
            for(auto& Subject:Map.Subjects) CleanPlayer(Subject);
            for(auto& Hub:Map.Hub)
            {
                Hub.Items.RemoveAll(Decoration);
                for(auto& Part:Hub.Compartments) Part.Items.RemoveAll(Decoration);
                // Shared crate contents are normalized against their definition
                // by InitializeCompartments after the streamed arena loads.
            }
        }
        S->Version=6;
    }
    if(S->Version<7)
    {
        const FString Backup=Path+TEXT(".pre-north");
        const FString Source=Read(Path) ? Path : Path+TEXT(".bak");
        if(!IFileManager::Get().FileExists(*Backup) && IFileManager::Get().Copy(*Backup,*Source)!=COPY_OK)
        { LastError=TEXT("Не удалось сохранить резервную копию сектора"); return false; }
        for(auto& P:S->Run.Forest.Players)
        {
            for(auto& Subject:S->Players) if(Subject.Id==P.Id) Subject.Water=P.Water;
            for(auto& M:S->Maps) for(auto& Subject:M.Subjects) if(Subject.Id==P.Id) Subject.Water=P.Water;
        }
        S->Version=7;
    }
    if(!GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>()->RecoverSector(S)) { LastError=TEXT("Сектор ожидает подтверждения результата боя. Восстановление выполняется автоматически.");return false; }
    // The selected snapshot must survive Host() and teardown of the old world.
    // RestoreWorld re-enables writes after constructing the selected world.
    Active = S; bTravel = true; return true;
}
bool UPersonaSaveSubsystem::SaveWorld()
{
    UWorld* W = GetWorld(); auto GM = W ? W->GetAuthGameMode<APersonaGameMode>() : nullptr;
    if (!GM || !PlayMap(MapPath(W)) || bTravel) return true;
    if (!Active && !NewSector()) return false;
    Active->Version = 9;
    if(auto H=APersonaHeistDirector::Get(W))H->Capture();
    if(auto P=APersonaProgression::Get(W)) P->Capture(Active->Progression);
    FPersonaMapRecord Snapshot; Snapshot.Map = MapPath(W); Snapshot.InventoryFormat = 3;
    if(auto D=APersonaTrialDirector::Get(W)) { D->Capture(Active->Run); Active->ForestResults=D->ForestResults;
        Active->Atlas=D->NorthAtlas.Tiles; Active->Harvest=D->NorthHarvest; Active->ForestDrops=D->NorthDrops; Active->ForestAvailableAt=D->ForestAvailableAt; }
    for (TActorIterator<APersonaCharacter> It(W); It; ++It)
    {
        auto R = Capture(*It); Snapshot.Subjects.Add(R);
        if (!R.NPC)
        {
            Active->Players.RemoveAll([&](const FPersonaSubjectRecord& P) { return P.Id == R.Id; }); Active->Players.Add(R);
        }
    }
    for (TActorIterator<APersonaProp> It(W); It; ++It)
    {
        if (It->Holder) continue; // Inventory is stored once, in its subject record.
        FPersonaObjectRecord R; R.Id = It->PersistentItemId;R.TrialRun=It->TrialRun; R.Transform = It->GetActorTransform();
        R.ActorClass=It->GetClass()->GetPathName(); R.Definition=It->Definition ? It->Definition->GetPathName() : FString(); R.Quantity=It->Quantity;
        R.Velocity = It->Mesh->GetPhysicsLinearVelocity(); R.AngularVelocity = It->Mesh->GetPhysicsAngularVelocityInDegrees();
        R.Sleeping = !It->Mesh->IsAnyRigidBodyAwake(); R.Holder = It->Holder ? It->Holder->PersistentId : FString(); Snapshot.Props.Add(R);
        Snapshot.Props.Last().Weapon=It->WeaponState;
        Snapshot.Props.Last().ContainerState=UPersonaLoot::Capture(*It).ContainerState;
    }
    for (TActorIterator<APersonaDoor> It(W); It; ++It) { FPersonaObjectRecord R; R.Id = It->GetName(); R.Open = It->bOpen; R.Transform = It->GetActorTransform(); Snapshot.Doors.Add(R); }
    for(TActorIterator<APersonaHubObject> It(W); It; ++It) { if(It->bTrialObject && Active->Run.Phase==EPersonaTrialPhase::Offered) continue; FPersonaHubRecord R; R.Id=It->PersistentId; R.Definition=It->Definition ? It->Definition->GetPathName() : FString(); R.Transform=It->GetActorTransform(); R.Open=It->bOpen; R.Powered=It->bPowered; R.Items=It->Loot->Items; R.Compartments=It->Loot->Compartments; R.Capacity=It->Loot->Capacity; Snapshot.Hub.Add(R); }
    Active->Maps.RemoveAll([&](const FPersonaMapRecord& M) { return M.Map == Snapshot.Map; }); Active->Maps.Add(Snapshot);
    Active->CurrentMap = Snapshot.Map; Active->Updated = FDateTime::UtcNow();
    Active->Teams = GM->GetGameState<APersonaGameState>()->Mode == EPersonaMode::Teams; Active->FriendlyFire = GM->bFriendlyFire;
    AutosaveElapsed = 0; const bool OK = Write();
    UE_LOG(LogTemp, Display, TEXT("PERSONA SAVE: %s success=%d subjects=%d props=%d"), *Active->Slot, OK, Snapshot.Subjects.Num(),Snapshot.Props.Num());
    return OK;
}
void UPersonaSaveSubsystem::PrepareTravel() { bTravel = true; }
bool UPersonaSaveSubsystem::RestoreWorld(APersonaGameMode* GM)
{
    bTravel = false; AutosaveElapsed = 0;
    if (!Active) return false;
    auto W = GM->GetWorld(); GM->bFriendlyFire = Active->FriendlyFire;
    if(Active->Run.Phase==EPersonaTrialPhase::Offered && !Active->CurrentMap.Contains(TEXT("TestChamber")))
    {
        Active->Teams=false;
        for(auto& Map:Active->Maps) for(auto& S:Map.Subjects) if(!S.NPC) S.Team=0;
        for(auto& S:Active->Players) if(!S.NPC) S.Team=0;
    }
    // Restore collision before waking saved bodies, props and NPCs below the hub.
    if(auto D=APersonaTrialDirector::Get(W); D && Active->Run.Phase!=EPersonaTrialPhase::Offered)
    { D->Restore(Active->Run); W->FlushLevelStreaming(EFlushLevelStreamingType::Full); D->SyncNorth(); }
    GM->GetGameState<APersonaGameState>()->Mode = Active->Teams ? EPersonaMode::Teams : EPersonaMode::Cooperative;
    const auto M = Active->Maps.FindByPredicate([&](const FPersonaMapRecord& R) { return R.Map == MapPath(W); });
    if (!M) return false;
    TMap<FString,APersonaCharacter*> Subjects;
    for (const auto& R : M->Subjects)
    {
        FActorSpawnParameters Params; Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto C = W->SpawnActor<APersonaCharacter>(R.NPC ? GM->NPCClass.Get() : GM->DefaultPawnClass.Get(),R.Transform,Params);
        if (!C) continue;
        FPersonaSubjectRecord Latest = R;
        if (!R.NPC)
            if (const auto P = Active->Players.FindByPredicate([&](const FPersonaSubjectRecord& S) { return S.Id == R.Id; }))
            { Latest.Water=P->Water; Latest.DryCollapse=P->DryCollapse; Latest.Health = P->Health; Latest.Stamina = P->Stamina; Latest.Hunger = P->Hunger; Latest.Team = P->Team; Latest.Ready = P->Ready; Latest.Inventory=P->Inventory; Latest.SelectedSlot=P->SelectedSlot; }
        Apply(C,Latest); RestoreInventory(C,Latest); C->bOffline = !R.NPC;
        if(!C->bDead && Active->Run.Lift==EPersonaLiftPhase::Arena &&
            (Active->Run.TrialId==TEXT("Construction") || Active->Run.TrialId==TEXT("Casino") || APersonaHeistDirector::IsHeist(Active->Run.TrialId)) &&
            (Active->Run.Participants.Contains(R.Id) || (R.NPC && (R.Id.StartsWith(Active->Run.Id+TEXT("_guard_")) || R.Id.StartsWith(Active->Run.Id+TEXT("_heist_"))))))
        { C->bTransit=true;C->OnRep_Transit();C->GetCharacterMovement()->DisableMovement(); }

        if (!R.NPC) { C->GetCharacterMovement()->StopMovementImmediately(); C->bRestoredBody = true; C->ResumeVelocity = R.Velocity; }
        Subjects.Add(R.Id,C);
    }
    for(const auto& R:Active->Vehicles)if(!APersonaHeistVehicle::Find(W,R.Id))
    {FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;if(auto Car=W->SpawnActor<APersonaHeistVehicle>(APersonaHeistVehicle::StaticClass(),R.Transform,P))Car->Restore(R);}
    if(auto H=APersonaHeistDirector::Get(W))H->Restore();
    for (const auto& R : M->Subjects)
        if (auto C = Subjects.FindRef(R.Id); C && R.NPC)
            if (auto AI = Cast<APersonaAIController>(C->GetController())) AI->RestoreState(R,Subjects.FindRef(R.Target));
    if (M->InventoryFormat >= 2)
    {
        // The saved world set is authoritative, including consumed pickups and
        // dynamic drops. Recreating only defaults would duplicate picked items.
        TArray<APersonaProp*> Defaults;
        for (TActorIterator<APersonaProp> It(W); It; ++It) if (!It->Holder) Defaults.Add(*It);
        for (auto Item : Defaults) Item->Destroy();
        for (const auto& R : M->Props)
        {
            UClass* Class=LoadClass<APersonaProp>(nullptr,*R.ActorClass); if (!Class) continue;
            auto Item=W->SpawnActorDeferred<APersonaProp>(Class,R.Transform,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
            if (!Item) continue;
            Item->Definition=R.Definition.IsEmpty() ? nullptr : LoadObject<UPersonaItemDefinition>(nullptr,*R.Definition);
            Item->Quantity=FMath::Clamp(R.Quantity,1,Item->StackLimit()); Item->PersistentItemId=R.Id;
            Item->WeaponState=R.Weapon;Item->TrialRun=R.TrialRun;
            Item->FinishSpawning(R.Transform);
            UPersonaLoot::RestoreContainer(Item,R.ContainerState);
            Item->Mesh->SetPhysicsLinearVelocity(R.Velocity); Item->Mesh->SetPhysicsAngularVelocityInDegrees(R.AngularVelocity);
            if (R.Sleeping) Item->Mesh->PutAllRigidBodiesToSleep();
        }
    }
    else
    {
        // Legacy sectors had a single held cube and no inventory.
        for (TActorIterator<APersonaProp> It(W); It; ++It)
            if (const auto R=M->Props.FindByPredicate([&](const FPersonaObjectRecord& P) { return P.Id==It->GetName(); }))
            {
                It->Mesh->SetSimulatePhysics(false); It->SetActorTransform(R->Transform,false,nullptr,ETeleportType::TeleportPhysics);
                auto C=Subjects.FindRef(R->Holder);
                if (C) C->Interaction->Store(*It);
                else { It->OnRep_Holder(); if(It->EnsureSafePlacement()) { It->Mesh->SetPhysicsLinearVelocity(R->Velocity); It->Mesh->SetPhysicsAngularVelocityInDegrees(R->AngularVelocity); if (R->Sleeping) It->Mesh->PutAllRigidBodiesToSleep(); } }
            }
    }
    for (TActorIterator<APersonaDoor> It(W); It; ++It)
        if (const auto R = M->Doors.FindByPredicate([&](const FPersonaObjectRecord& D) { return D.Id == It->GetName(); }))
        { It->SetActorTransform(R->Transform); It->bOpen = R->Open; It->OnRep_Open(); }
    GM->GetGameState<APersonaGameState>()->NPCCount = M->Subjects.FilterByPredicate([](const FPersonaSubjectRecord& R) { return R.NPC; }).Num();
    RestoreHubObjects();
    return true;
}
void UPersonaSaveSubsystem::RestoreHubObjects()
{
    if(!Active) return;
    auto M=Active->Maps.FindByPredicate([&](const auto& R){return R.Map==MapPath(GetWorld());}); if(!M) return;
    for(const auto& R:M->Hub)
    {
        APersonaHubObject* Object=nullptr; for(TActorIterator<APersonaHubObject> It(GetWorld());It;++It) if(It->PersistentId==R.Id) { Object=*It; break; }
        if(!Object && R.Id==TEXT("MigrationStorage")) { Object=GetWorld()->SpawnActor<APersonaHubObject>(APersonaHubObject::StaticClass(),R.Transform); Object->PersistentId=R.Id; Object->Configure(LoadObject<UPersonaHubAsset>(nullptr,*R.Definition)); }
        if(Object)
        {
            // Terminals are fixed map fixtures. Old saves must not undo an authored relocation.
            const bool FixedTerminal=Object->Definition && Object->Definition->Kind==EPersonaHubKind::Terminal;
            if(!Object->bLiftMounted && !FixedTerminal) Object->SetActorTransform(R.Transform);
            Object->bOpen=R.Open;Object->bPowered=R.Powered;Object->Loot->Items=R.Items;Object->Loot->Capacity=R.Capacity;Object->Loot->Compartments=R.Compartments;Object->InitializeCompartments();
            if(R.Compartments.IsEmpty() && R.Open && !Object->Loot->Compartments.IsEmpty()) Object->Loot->Compartments[0].Open=true;
        }
    }
}
bool UPersonaSaveSubsystem::Rejoin(APlayerController* PC)
{
    auto PS = PC->GetPlayerState<APersonaPlayerState>(); if (!PS || PS->PersistentId.IsEmpty()) return false;
    for (TActorIterator<APersonaCharacter> It(PC->GetWorld()); It; ++It)
        if (!It->bNPC && It->PersistentId == PS->PersistentId && !It->GetController())
        {
            // Capture the live abandoned body: damage incurred while absent wins over disk.
            auto R = Capture(*It);
            if (It->bRestoredBody) R.Velocity = It->ResumeVelocity;
            It->bRestoredBody = false;
            It->bOffline = false; PC->Possess(*It); Apply(*It,R);
            // ClientRestart clears crouch intent and velocity. Restore the owner's
            // input state after possession so its next move does not undo the save.
            It->ClientResumeMovement(R.Crouched, R.Velocity);
            It->ForceNetUpdate(); return true;
        }
    return false;
}
void UPersonaSaveSubsystem::Tick(float Delta)
{
    if (!GetWorld() || !GetWorld()->IsGameWorld() || !GetWorld()->GetAuthGameMode<APersonaGameMode>() || bTravel) return;
    AutosaveElapsed += Delta;
    if (AutosaveElapsed >= 30) { AutosaveElapsed = 0; if (!SaveWorld()) if (auto GI = Cast<UPersonaGameInstance>(GetGameInstance())) GI->Status = LastError; }
}

void UPersonaSaveSubsystem::RestorePlayerInventory(APersonaCharacter* C)
{
    if (Active && C)
        if (const auto R=Active->Players.FindByPredicate([&](const FPersonaSubjectRecord& S) { return S.Id==C->PersistentId; })) RestoreInventory(C,*R);
}
FPersonaSubjectRecord UPersonaSaveSubsystem::CaptureSubject(APersonaCharacter* C) { return Capture(C); }
void UPersonaSaveSubsystem::RestoreSubject(APersonaCharacter* C,const FPersonaSubjectRecord& R,bool Inventory)
{ Apply(C,R);if(Inventory) RestoreInventory(C,R); }
