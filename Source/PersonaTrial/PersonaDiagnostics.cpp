#include "PersonaDiagnostics.h"
#include "PersonaHeists.h"
#include "PersonaHeistVehicle.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "PersonaProgression.h"
#include "PersonaCasinoTables.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaInteraction.h"
#include "PersonaAttributes.h"
#include "PersonaOnline.h"
#include "PersonaAI.h"
#include "PersonaSave.h"
#include "PersonaBattle.h"
#include "PersonaBattleArena.h"
#include "PersonaHub.h"
#include "PersonaLoot.h"
#include "PersonaWeapon.h"
#include "PersonaMovement.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace.h"
#include "PersonaPanel.h"
#include "InputKeyEventArgs.h"
#include "Framework/Application/SlateApplication.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/ComboBoxString.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/EditableTextBox.h"
#include "Components/WrapBox.h"
#include "Components/Border.h"
#include "Components/WidgetSwitcher.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/DamageEvents.h"
#include "Kismet/GameplayStatics.h"
#include "PersonaMenu.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "BrainComponent.h"
#include "Perception/AISense_Hearing.h"
#include "Perception/AIPerceptionComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"
#include "Engine/NetDriver.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Json.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavMesh/RecastNavMesh.h"
#include "DynamicRHI.h"
#include "AudioMixerBlueprintLibrary.h"
#include "RenderTimer.h"
#include "Kismet/KismetSystemLibrary.h"

void UPersonaDiagnostics::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
#if !UE_BUILD_SHIPPING
    bEnabled = FParse::Value(FCommandLine::Get(), TEXT("PersonaDiagnostics="), Role)
        && !Role.IsEmpty() && Role.Len() < 32;
    for (TCHAR C : Role) bEnabled &= FChar::IsAlnum(C) || C == TEXT('_');
    Directory = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT(".work/Diagnostics"));
    if (bEnabled) IFileManager::Get().MakeDirectory(*Directory, true);
#endif
}
void UPersonaDiagnostics::TraceMotion()
{
    const double Now=FPlatformTime::Seconds();
    for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->bNPC || (bTracePlayers && !It->bOffline))
    {
        auto F=MakeShared<FJsonObject>(); auto M=It->GetCharacterMovement(); auto Mesh=It->GetMesh();
        F->SetNumberField(TEXT("time"),Now); F->SetNumberField(TEXT("serverTime"),It->ServerTime());
        F->SetStringField(TEXT("id"),It->PersistentId); F->SetStringField(TEXT("capsule"),It->GetActorLocation().ToString());
        F->SetStringField(TEXT("mesh"),Mesh->GetComponentLocation().ToString()); F->SetStringField(TEXT("root"),Mesh->GetBoneLocation(TEXT("root")).ToString());
        F->SetStringField(TEXT("pelvis"),Mesh->GetBoneLocation(TEXT("pelvis")).ToString());
        F->SetStringField(TEXT("head"),Mesh->GetBoneLocation(TEXT("head")).ToString());
        F->SetStringField(TEXT("footL"),Mesh->GetBoneLocation(TEXT("foot_l")).ToString()); F->SetStringField(TEXT("footR"),Mesh->GetBoneLocation(TEXT("foot_r")).ToString());
        F->SetStringField(TEXT("velocity"),It->GetVelocity().ToString()); F->SetStringField(TEXT("acceleration"),M->GetCurrentAcceleration().ToString());
        F->SetNumberField(TEXT("yaw"),It->GetActorRotation().Yaw); F->SetNumberField(TEXT("mode"),M->MovementMode);
        F->SetNumberField(TEXT("floorZ"),M->CurrentFloor.HitResult.ImpactPoint.Z);
        F->SetBoolField(TEXT("npc"),It->bNPC); F->SetNumberField(TEXT("role"),int(It->GetLocalRole()));
        F->SetNumberField(TEXT("smoothing"),int(M->NetworkSmoothingMode));
        F->SetBoolField(TEXT("smoothingComplete"),M->bNetworkSmoothingComplete);
        if(auto Anim=Cast<UPersonaAnimInstance>(Mesh->GetAnimInstance()))
        {
            UObject* Clip=It->Traversal.Active ? Anim->ClimbClip.Get() : M->IsFalling() ? Anim->JumpClip.Get()
                : It->bIsCrouched ? static_cast<UObject*>(Anim->CrouchLocomotion.Get()) : static_cast<UObject*>(Anim->Locomotion.Get());
            if(It->AttackState.Playing && Anim->AttackClips.IsValidIndex(It->AttackState.Variant)) Clip=Anim->AttackClips[It->AttackState.Variant];
            F->SetStringField(TEXT("animation"),GetNameSafe(Clip));
            F->SetNumberField(TEXT("gaitPhase"),Anim->GaitPhase);
            F->SetBoolField(TEXT("footContactL"),Anim->FootContact[0]); F->SetBoolField(TEXT("footContactR"),Anim->FootContact[1]);
        }
        F->SetNumberField(TEXT("collisionRevision"),CastChecked<UPersonaMovement>(M)->CollisionRevision);
        F->SetBoolField(TEXT("dead"),It->bDead); F->SetBoolField(TEXT("crouched"),It->bIsCrouched); F->SetBoolField(TEXT("climbing"),It->Traversal.Active);
        F->SetBoolField(TEXT("floorContact"),M->CurrentFloor.bBlockingHit); F->SetBoolField(TEXT("movementAdjustment"),M->bJustTeleported);
        F->SetNumberField(TEXT("hitSequence"),It->Reaction.Sequence); F->SetNumberField(TEXT("attackSequence"),It->AttackState.Sequence);
        F->SetBoolField(TEXT("attacking"),It->AttackState.Playing);
        if(auto AI=Cast<APersonaAIController>(It->Controller)) { F->SetNumberField(TEXT("pathRevision"),AI->PathRevision); F->SetNumberField(TEXT("tactic"),int(AI->Tactic)); }
        MotionFrames.Add(MakeShared<FJsonValueObject>(F));
    }
    if(Now>=MotionTraceEnd)
    {
        auto Root=MakeShared<FJsonObject>(); Root->SetArrayField(TEXT("frames"),MotionFrames); FString Text;
        FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Text));
        FFileHelper::SaveStringToFile(Text,*(Directory/(Role+TEXT("_motion.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        MotionFrames.Reset(); MotionTraceEnd=0;
    }
}
void UPersonaDiagnostics::Tick(float DeltaTime)
{
    UWorld* World = GetWorld();
    if (!World || !World->IsGameWorld()) return;
    auto PC = GetGameInstance()->GetFirstLocalPlayerController();
    if (!PC) return;
    if(MotionTraceEnd>0) TraceMotion();
    if(CaptureDuration>0)
    {
        const double Elapsed=FPlatformTime::Seconds()-CaptureStart;
        if(Elapsed>=CaptureDuration)
        {
            UAudioMixerBlueprintLibrary::StopRecordingOutput(this,EAudioRecordingExportType::WavFile,TEXT("Audio"),CaptureDirectory);
            auto Record=MakeShared<FJsonObject>(); Record->SetNumberField(TEXT("duration"),Elapsed);
            TArray<TSharedPtr<FJsonValue>> Times; for(double T:CaptureTimes) Times.Add(MakeShared<FJsonValueNumber>(T)); Record->SetArrayField(TEXT("times"),Times);
            FString Json; FJsonSerializer::Serialize(Record,TJsonWriterFactory<>::Create(&Json));
            FFileHelper::SaveStringToFile(Json,*(CaptureDirectory/TEXT("frames.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
            CaptureDuration=0;
        }
        else if(Elapsed>=CaptureNext && !FScreenshotRequest::IsScreenshotRequested())
        {
            FScreenshotRequest::RequestScreenshot(CaptureDirectory/FString::Printf(TEXT("Frame_%04d.png"),CaptureTimes.Num()),true,false);
            CaptureTimes.Add(Elapsed); CaptureNext=Elapsed+1.0/CaptureFPS;
        }
    }
    if (SpinRate != 0) { auto View=PC->GetControlRotation(); View.Yaw += SpinRate*DeltaTime; PC->SetControlRotation(View); }
    if (auto C=Cast<APersonaCharacter>(PC->GetPawn()); C && C->Interaction->Held && C->CarryAlpha>.99f)
    {
        auto Held=C->Interaction->Held;
        if (Held->OwnerViewMesh->GetAttachParent()==C->Camera)
        {
            const auto Actual=Held->OwnerViewMesh->GetComponentTransform().GetRelativeTransform(C->Camera->GetComponentTransform());
            const auto Expected=Held->CarryLocal();
            MaxViewPositionError=FMath::Max(MaxViewPositionError,FVector::Distance(Actual.GetLocation(),Expected.GetLocation()));
            MaxViewRotationError=FMath::Max(MaxViewRotationError,static_cast<double>(FMath::RadiansToDegrees(Actual.GetRotation().AngularDistance(Expected.GetRotation()))));
            ++ViewSamples;
        }
    }
    if (PC->GetPawn() && !MoveInput.IsNearlyZero())
    {
        PC->GetPawn()->AddMovementInput(PC->GetPawn()->GetActorForwardVector(), MoveInput.X);
        PC->GetPawn()->AddMovementInput(PC->GetPawn()->GetActorRightVector(), MoveInput.Y);
    }
    if (FPlatformTime::Seconds() < NextSample) return;
    NextSample = FPlatformTime::Seconds() + SampleInterval;
    FString Text;
    const FString Inbox = Directory / (Role + TEXT(".command"));
    if (FFileHelper::LoadFileToString(Text, *Inbox))
    {
        IFileManager::Get().Delete(*Inbox);
        TSharedPtr<FJsonObject> Command;
        if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Command)) Execute(Command);
    }
    Snapshot();
}
void UPersonaDiagnostics::Execute(const TSharedPtr<FJsonObject>& Command)
{
    auto BasePC = GetGameInstance()->GetFirstLocalPlayerController();
    const FString CommonOp = Command->GetStringField(TEXT("op"));
    auto Saves = GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();
    auto Online = GetGameInstance()->GetSubsystem<UPersonaOnline>();
    if (CommonOp == TEXT("menu"))
    {
        TArray<UUserWidget*> Widgets; UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Widgets,UPersonaMenu::StaticClass(),true);
        for (auto Widget : Widgets) CastChecked<UPersonaMenu>(Widget)->Activate(Command->GetStringField(TEXT("action")),Command->HasField(TEXT("index")) ? Command->GetIntegerField(TEXT("index")) : 0);
        return;
    }
    if(CommonOp==TEXT("load_sector"))
    { if(Saves->SelectSector(Command->GetStringField(TEXT("slot")))) Online->Host(); return; }
    if(CommonOp==TEXT("legacy_trial_save") && Saves->Active && BasePC && BasePC->HasAuthority())
    {
        Saves->SaveWorld(); auto Legacy=DuplicateObject<UPersonaSectorSave>(Saves->Active,this);
        Legacy->Run.TrialId=NAME_None; Legacy->Run.Respect=-30; Legacy->Run.Penalty=3; Legacy->Run.Bonus=20;
        TArray<uint8> Bytes;
        if(UGameplayStatics::SaveGameToMemory(Legacy,Bytes)) FFileHelper::SaveArrayToFile(Bytes,*(Directory/(Role+TEXT("_legacy_trial.sav"))));
        return;
    }
    if (CommonOp == TEXT("save")) { Saves->SaveWorld(); return; }
    if(CommonOp==TEXT("restore_legacy_terminal") && Saves->Active && BasePC && BasePC->HasAuthority())
    {
        // Opt-in compatibility fixture: exercise a pre-relocation hub record.
        Saves->SaveWorld();
        for(auto& Map:Saves->Active->Maps) for(auto& Hub:Map.Hub)
            if(Hub.Id==TEXT("HubTrialTerminal")) Hub.Transform.SetTranslation(FVector(445,222,0));
        Saves->RestoreHubObjects();return;
    }
    if(CommonOp==TEXT("legacy_save") && Saves->Active && BasePC && BasePC->HasAuthority())
    {
        Saves->SaveWorld();
        auto Legacy=DuplicateObject<UPersonaSectorSave>(Saves->Active,this);
        Legacy->Version=3; Legacy->Run.DifficultyPlayers=1; Legacy->Run.PendingNPC=0;
        Legacy->Run.ReinforcementRemaining=0;
        for(auto& Map:Legacy->Maps) for(auto& Hub:Map.Hub)
        {
            for(const auto& Part:Hub.Compartments) Hub.Items.Append(Part.Items);
            Hub.Compartments.Reset();
        }
        TArray<uint8> Bytes;
        if(UGameplayStatics::SaveGameToMemory(Legacy,Bytes)) FFileHelper::SaveArrayToFile(Bytes,*(Directory/(Role+TEXT("_legacy.sav"))));
        return;
    }
    if(CommonOp==TEXT("legacy_interactions_save") && Saves->Active && BasePC && BasePC->HasAuthority())
    {
        Saves->SaveWorld(); auto Legacy=DuplicateObject<UPersonaSectorSave>(Saves->Active,this); Legacy->Version=5;
        FPersonaInventoryRecord Tool; Tool.ActorClass=APersonaProp::StaticClass()->GetPathName();
        Tool.Definition=TEXT("/Game/Persona/Items/DA_HUB_Hammer.DA_HUB_Hammer"); Tool.Id=TEXT("LegacyWorkbenchTool");
        for(auto& Player:Legacy->Players) { Player.Inventory.SetNum(3); Player.Inventory[2]=Tool; }
        for(auto& Map:Legacy->Maps)
        {
            for(auto& Subject:Map.Subjects) if(!Subject.NPC) { Subject.Inventory.SetNum(3); Subject.Inventory[2]=Tool; }
            FPersonaObjectRecord Loose; Loose.ActorClass=Tool.ActorClass; Loose.Definition=TEXT("/Game/Persona/Items/DA_HUB_Wrench.DA_HUB_Wrench"); Loose.Id=TEXT("LegacyLooseWrench"); Loose.Transform=FTransform(FVector(0,1100,150)); Map.Props.Add(Loose);
            for(auto& Hub:Map.Hub)
            {
                if(Hub.Id.StartsWith(TEXT("TRIAL01_Container_")) && !Hub.Compartments.IsEmpty())
                {
                    int32 Index=0; for(const auto& Record:Hub.Items) Hub.Compartments[Index++%Hub.Compartments.Num()].Items.Add(Record);
                    Hub.Items.Reset();
                }
                if(Hub.Id==TEXT("HUB_Chest_01") && !Hub.Compartments.IsEmpty())
                { auto Box=Tool; Box.Definition=TEXT("/Game/Persona/Items/DA_HUB_Toolbox.DA_HUB_Toolbox"); Box.Id=TEXT("LegacyStoredToolbox"); Hub.Compartments[0].Items.Add(Box); }
            }
        }
        TArray<uint8> Bytes;
        if(UGameplayStatics::SaveGameToMemory(Legacy,Bytes)) FFileHelper::SaveArrayToFile(Bytes,*(Directory/(Role+TEXT("_legacy_interactions.sav"))));
        return;
    }
    if(CommonOp==TEXT("sample_interval")) { SampleInterval=FMath::Clamp(float(Command->GetNumberField(TEXT("seconds"))),.02f,2.f); return; }
    if(CommonOp==TEXT("motion_trace")) { bTracePlayers=Command->HasField(TEXT("players")) && Command->GetBoolField(TEXT("players")); MotionFrames.Reset(); MotionTraceEnd=FPlatformTime::Seconds()+FMath::Clamp(Command->GetNumberField(TEXT("seconds")),1.,60.); return; }
    if(CommonOp==TEXT("record") && FApp::CanEverRender() && CaptureDuration==0)
    {
        CaptureDirectory=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT(".work/Capture")/(Role+TEXT("_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)));
        IFileManager::Get().MakeDirectory(*CaptureDirectory,true); CaptureTimes.Reset(); CaptureNext=0; CaptureStart=FPlatformTime::Seconds();
        CaptureDuration=FMath::Clamp(Command->GetNumberField(TEXT("seconds")),1.,20.);
        CaptureFPS=Command->HasField(TEXT("fps")) ? FMath::Clamp(Command->GetNumberField(TEXT("fps")),6.,60.) : 12;
        UAudioMixerBlueprintLibrary::StartRecordingOutput(this,CaptureDuration); return;
    }
    if (CommonOp == TEXT("console")) { if(BasePC) BasePC->ConsoleCommand(Command->GetStringField(TEXT("value")),true); return; }
    if (CommonOp == TEXT("host")) { Online->Host(); return; }
    if (CommonOp == TEXT("find")) { Online->Find(); return; }
    if (CommonOp == TEXT("join")) { Online->Join(0); return; }
    if (CommonOp == TEXT("leave")) { Online->Leave(); return; }
    if (CommonOp == TEXT("connect")) { BasePC->ClientTravel(Command->HasField(TEXT("address")) ? Command->GetStringField(TEXT("address")) : TEXT("127.0.0.1:7777"),TRAVEL_Absolute); return; }
    if (CommonOp == TEXT("shot"))
    {
        const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Artifacts/Previews")/(Role+TEXT("_game.png")));
        FScreenshotRequest::RequestScreenshot(Path,true,false); return;
    }
    if (CommonOp == TEXT("quit")) { Saves->SaveWorld(); UKismetSystemLibrary::QuitGame(this,BasePC,EQuitPreference::Quit,false); return; }
    auto PC = Cast<APersonaPlayerController>(GetGameInstance()->GetFirstLocalPlayerController());
    if (!PC || !PC->GetPawn()) return;
    auto C = Cast<APersonaCharacter>(PC->GetPawn());
    const FString Op = Command->GetStringField(TEXT("op"));
    UE_LOG(LogTemp, Display, TEXT("PERSONA DIAGNOSTIC %s: %s"), *Role, *Op);
    if (Op == TEXT("ready")) PC->ServerSetReady(true);
    else if(Op==TEXT("battle"))
    {
        auto B=GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>();const FString Action=Command->GetStringField(TEXT("action"));
        if(Action==TEXT("open")) PC->ServerBattleOpen(true);
        else if(Action==TEXT("find")) B->Find(false);
        else if(Action==TEXT("challenge")) B->Challenge(Command->HasField(TEXT("index")) ? Command->GetIntegerField(TEXT("index")) : 0);
        else if(Action==TEXT("accept")) PC->ServerBattleAnswer(true);
        else if(Action==TEXT("cancel")) PC->ServerBattleAnswer(false);
        else if(Action==TEXT("ready")) PC->ServerBattleReady(true);
        else if(Action==TEXT("lift")) B->UseLift(C);
        else if(Action==TEXT("hold_commit") && PC->HasAuthority()) B->bDiagnosticHoldCommit=Command->GetBoolField(TEXT("hold"));
        else if(Action==TEXT("hold_return") && PC->HasAuthority()) B->bDiagnosticHoldReturn=Command->GetBoolField(TEXT("hold"));
        else if(Action==TEXT("shrink") && PC->HasAuthority()) { if(auto A=APersonaBattleArena::Get(GetWorld())) A->FightAt=A->GetWorld()->GetGameState()->GetServerWorldTimeSeconds()-Command->GetNumberField(TEXT("elapsed")); }
    }
    else if(Op==TEXT("decision")) { if(Command->GetBoolField(TEXT("accept"))) PC->ServerAcceptTrial(Command->HasField(TEXT("trialId")) ? FName(*Command->GetStringField(TEXT("trialId"))) : FName(TEXT("Shooting"))); }
    else if(Op==TEXT("terminal")) PC->ClientTrialTerminal();
    else if(Op==TEXT("progression"))
    {
        if(auto P=APersonaProgression::Get(GetWorld())) {
            const FString A=Command->GetStringField(TEXT("action"));
            if(A==TEXT("build")) C->Interaction->ServerBuild(Command->GetNumberField(TEXT("yaw")));
            else if(A==TEXT("open")) P->OpenCasino(C);
            else if(A==TEXT("casino")) C->Interaction->ServerCasino(Command->GetStringField(TEXT("round")),Command->GetIntegerField(TEXT("step")),Command->GetStringField(TEXT("move")),Command->GetIntegerField(TEXT("value")));
            else if(A==TEXT("fixture") && PC->HasAuthority()) {
                auto& R=P->State.Round;
                if(Command->HasField(TEXT("installed"))) { P->Installed=Command->GetIntegerField(TEXT("installed"));P->Refresh(); }
                if(Command->HasField(TEXT("danger"))) R.Danger=Command->GetIntegerField(TEXT("danger"));
                if(Command->HasField(TEXT("delivered"))) P->Delivered=Command->GetIntegerField(TEXT("delivered"));
                if(Command->HasField(TEXT("wins"))) P->CasinoWins=Command->GetIntegerField(TEXT("wins"));
                if(Command->HasField(TEXT("result"))) R.Results={12,2,Command->GetIntegerField(TEXT("result"))};
            }
        }
    }
    else if(Op==TEXT("heist_fixture") && PC->HasAuthority())
    {
        if(auto H=APersonaHeistDirector::Get(GetWorld()))
        {
            if(Command->HasField(TEXT("elapsed")))H->State.Elapsed=Command->GetNumberField(TEXT("elapsed"));
            if(Command->HasField(TEXT("alarm")))H->Alarm(C);
            if(Command->HasField(TEXT("recon")))H->Recon=Command->GetIntegerField(TEXT("recon"));
            if(Command->HasField(TEXT("vault"))){H->State.Vault=H->Vault=Command->GetBoolField(TEXT("vault"));}
            // Opt-in capacity fixture; no normal-game route creates these cars.
            if(Command->HasField(TEXT("ownedCars")))
            {
                const int32 Count=FMath::Clamp(Command->GetIntegerField(TEXT("ownedCars")),0,4);int32 Existing=0;
                for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->Owned)++Existing;
                for(int32 I=Existing;I<Count;++I){auto V=GetWorld()->SpawnActor<APersonaHeistVehicle>(FVector(-2500,I*600,50),FRotator::ZeroRotator);if(V)V->Owned=true;}
            }
            H->Capture();
        }
    }
    else if(Op==TEXT("table"))
    {
        if(auto Table=APersonaCasinoTable::Get(GetWorld(),Command->GetIntegerField(TEXT("table"))))
        {
            const FString Move=Command->GetStringField(TEXT("move"));const int32 Value=Command->HasField(TEXT("value"))?Command->GetIntegerField(TEXT("value")):0;
            if(Move==TEXT("fixture") && PC->HasAuthority())
            {
                if(Command->HasField(TEXT("deck"))){Table->Record.Deck.Reset();for(auto V:Command->GetArrayField(TEXT("deck")))Table->Record.Deck.Add(V->AsNumber());Table->Record.Cursor=0;}
                if(Command->HasField(TEXT("results"))){Table->Record.Results.Reset();for(auto V:Command->GetArrayField(TEXT("results")))Table->Record.Results.Add(V->AsNumber());}
                if(Command->HasField(TEXT("danger")))Table->Record.Danger=Value;
                if(Command->HasField(TEXT("remaining")))Table->Deadline=GetWorld()->GetGameState()->GetServerWorldTimeSeconds()+Command->GetNumberField(TEXT("remaining"));
            }
            else C->Interaction->ServerCasino(TEXT("table:")+FString::FromInt(Table->TableIndex),Command->HasField(TEXT("revision"))?Command->GetIntegerField(TEXT("revision")):Table->Revision,Move,Value);
        }
    }
    else if(Op==TEXT("table_packet"))
    {if(auto T=APersonaCasinoTable::Get(GetWorld(),Command->GetIntegerField(TEXT("table"))))C->Interaction->ServerTableDrop(T,Command->GetStringField(TEXT("hand")),Command->GetIntegerField(TEXT("revision")),FCString::Atoi64(*Command->GetStringField(TEXT("request"))),FName(*Command->GetStringField(TEXT("role"))),Command->GetIntegerField(TEXT("index")),Command->GetIntegerField(TEXT("amount")),FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))));}
    else if(Op==TEXT("vehicle"))
    {
        auto Car=APersonaHeistVehicle::Find(GetWorld(),Command->GetStringField(TEXT("id")));const FString Action=Command->GetStringField(TEXT("action"));
        if(Car && PC->HasAuthority())
        {
            if(Action==TEXT("place")){Car->GetVehicleMovementComponent()->DestroyPhysicsState();Car->GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);Car->GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);Car->SetActorLocationAndRotation(FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))),FRotator(0,Command->GetNumberField(TEXT("yaw")),0),false,nullptr,ETeleportType::TeleportPhysics);Car->GetVehicleMovementComponent()->RecreatePhysicsState();}
            else if(Action==TEXT("seat")){APersonaCharacter* Rider=C;if(Command->HasField(TEXT("actor")))for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->GetName()==Command->GetStringField(TEXT("actor")))Rider=*I;Car->Enter(Rider,Command->GetIntegerField(TEXT("seat")));}
            else if(Action==TEXT("panel"))Car->Panel(C);
        }
        if(Action==TEXT("control"))C->ServerVehicleAction(Command->GetStringField(TEXT("move")),Command->GetIntegerField(TEXT("value")));
    }
    else if(Op==TEXT("drive") && PC->HasAuthority() && C->Vehicle && C->VehicleSeat==0)
    {
        auto Car=C->Vehicle;
        if(Command->HasField(TEXT("clear")) && Command->GetBoolField(TEXT("clear")))
        {Car->Tags.Remove(TEXT("PersonaDiagnosticDrive"));Car->Input=FPersonaVehicleInput();Car->Handbrake=true;}
        else
        {
            Car->Tags.AddUnique(TEXT("PersonaDiagnosticDrive"));FPersonaVehicleInput Input;
            Input.Throttle=Command->GetNumberField(TEXT("throttle"));Input.Brake=Command->GetNumberField(TEXT("brake"));Input.Clutch=Command->GetNumberField(TEXT("clutch"));Input.Steering=Command->GetNumberField(TEXT("steer"));
            C->ServerDrive(Car,Input,Car->LastInputSequence+1);
        }
    }
    else if(Op==TEXT("abort_heist"))PC->ServerAbortHeist();
    else if(Op==TEXT("admin_give")) PC->ServerGiveItem(Command->GetStringField(TEXT("item")),Command->GetIntegerField(TEXT("quantity")));
    else if(Op==TEXT("admin_action")) PC->ServerAdminAction(Command->GetStringField(TEXT("action")),Command->HasField(TEXT("argument"))?Command->GetStringField(TEXT("argument")):FString(),Command->HasField(TEXT("value"))?Command->GetIntegerField(TEXT("value")):0,Command->HasField(TEXT("player"))?Command->GetIntegerField(TEXT("player")):-1);
    else if(Op==TEXT("npc_drop_fixture") && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->bNPC && It->IsAlive() && It->GetName()==Command->GetStringField(TEXT("actor")))
        {
            auto D=APersonaTrialDirector::Get(GetWorld());const FString Prefix=D ? D->Run.Id : TEXT("Fixture");
            for(int I=0;I<10000;++I)
            {
                const FString Id=Prefix+TEXT("-syringe-")+FString::FromInt(I);
                FRandomStream Random(GetTypeHash(Id+TEXT("/Game/Persona/Items/DA_Syringe.DA_Syringe")));
                if(Random.FRand()<.05f) { It->PersistentId=Id;break; }
            }
        }
    }
    else if(Op==TEXT("admin_select"))
    {
        TArray<UUserWidget*> Panels;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UPersonaPanel::StaticClass(),false);
        for(auto W:Panels){auto P=CastChecked<UPersonaPanel>(W);const FString Field=Command->GetStringField(TEXT("field"));
            if(Field==TEXT("trial"))P->AdminTrials->SetSelectedIndex(P->AdminTrialIds.IndexOfByKey(Command->GetStringField(TEXT("id"))));
            else if(Field==TEXT("car"))P->AdminCars->SetSelectedIndex(P->AdminCarIds.IndexOfByKey(Command->GetStringField(TEXT("id"))));
            else if(Field==TEXT("player"))P->AdminPlayers->SetSelectedIndex(P->AdminPlayerIds.IndexOfByKey(Command->GetIntegerField(TEXT("id"))));}
    }
    else if(Op==TEXT("ui_text"))
    {
        if(Command->GetStringField(TEXT("field"))==TEXT("casino_amount"))
        {
            if(auto P=C->Interaction->CasinoPanel;P && P->TableAmount){P->TableAmount->SetText(FText::FromString(Command->GetStringField(TEXT("text"))));P->TableAmount->OnTextChanged.Broadcast(P->TableAmount->GetText());P->TableAmount->SetKeyboardFocus();}return;
        }
        TArray<UUserWidget*> Panels;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UPersonaPanel::StaticClass(),false);
        for(auto W:Panels)
        {
            auto Panel=CastChecked<UPersonaPanel>(W);const FString Field=Command->GetStringField(TEXT("field"));
            auto Input=Field==TEXT("trial") ? Panel->TrialSearch : Field==TEXT("item") ? Panel->ItemSearch : Panel->ConsoleInput;
            if(!Input)continue;Input->SetText(FText::FromString(Command->GetStringField(TEXT("text"))));Input->OnTextChanged.Broadcast(Input->GetText());Input->SetKeyboardFocus();
            if(Command->HasField(TEXT("commit")) && Command->GetBoolField(TEXT("commit"))) Input->OnTextCommitted.Broadcast(Input->GetText(),ETextCommit::OnEnter);
        }
    }
    else if(Op==TEXT("pointer") && FSlateApplication::IsInitialized())
    {
        TArray<UUserWidget*> Panels;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UPersonaPanel::StaticClass(),false);
        if(Panels.Num())
        {
            UWidget* Surface=C->Interaction->CasinoPanel && (C->Interaction->CasinoPanel->TableMode || C->Interaction->CasinoPanel->CashierMode)?static_cast<UWidget*>(C->Interaction->CasinoPanel.Get()):static_cast<UWidget*>(Panels[0]);
            const FVector2D At=Surface->GetCachedGeometry().LocalToAbsolute(FVector2D(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y"))));const bool Down=Command->HasField(TEXT("held")) && Command->GetBoolField(TEXT("held"));const FKey Button=Command->HasField(TEXT("button")) && Command->GetStringField(TEXT("button"))==TEXT("right")?EKeys::RightMouseButton:EKeys::LeftMouseButton;TSet<FKey> Buttons;if(Down)Buttons.Add(Button);
            static FVector2D LastDiagnosticPointer=At;FPointerEvent Event(0,0,At,LastDiagnosticPointer,Buttons,Button,Command->HasField(TEXT("wheel"))?Command->GetNumberField(TEXT("wheel")):0,FModifierKeysState());LastDiagnosticPointer=At;const FString Action=Command->GetStringField(TEXT("action"));
            if(Action==TEXT("down"))FSlateApplication::Get().ProcessMouseButtonDownEvent(nullptr,Event);else if(Action==TEXT("up"))FSlateApplication::Get().ProcessMouseButtonUpEvent(Event);else if(Action==TEXT("wheel"))FSlateApplication::Get().ProcessMouseWheelOrGestureEvent(Event,nullptr);else FSlateApplication::Get().ProcessMouseMoveEvent(Event);
        }
    }
    else if(Op==TEXT("ui_click"))
    {
        TArray<UUserWidget*> Panels;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UUserWidget::StaticClass(),false);
        for(auto Panel:Panels) if(Panel->WidgetTree)
        {
            TArray<UWidget*> Widgets;Panel->WidgetTree->GetAllWidgets(Widgets);
            for(auto W:Widgets) if(auto B=Cast<UButton>(W);B && B->GetIsEnabled())
                if(auto Label=Cast<UTextBlock>(B->GetChildAt(0));Label && Label->GetText().ToString()==Command->GetStringField(TEXT("text"))) { B->OnClicked.Broadcast();return; }
        }
    }
    else if(Op==TEXT("fire")) C->Weapon->Fire();
    else if(Op==TEXT("aim")) C->Weapon->SetAim(Command->GetBoolField(TEXT("held")));
    else if(Op==TEXT("reload")) C->Weapon->Load(Command->GetBoolField(TEXT("held")));
    else if(Op==TEXT("unload")) C->Weapon->Unload(Command->GetBoolField(TEXT("held")));
    else if(Op==TEXT("pump")) C->Weapon->Pump();
    else if(Op==TEXT("safety")) C->Weapon->Safety();
    else if(Op==TEXT("inspect")) C->Weapon->Inspect();
    else if(Op==TEXT("charge")) { if(Command->GetBoolField(TEXT("held"))) C->Interaction->BeginDrop(); else C->Interaction->EndDrop(); }
    else if(Op==TEXT("cancel")) C->Interaction->CancelActions();
    else if(Op==TEXT("close_loot")) C->Interaction->CloseLoot();
    else if(Op==TEXT("loot"))
    {
        AActor* Target=nullptr;
        for(TActorIterator<AActor> It(GetWorld());It;++It) if(It->GetName()==Command->GetStringField(TEXT("actor"))) { Target=*It; break; }
        if(Target) C->Interaction->ServerLoot(Target,Command->GetIntegerField(TEXT("index")),Command->GetBoolField(TEXT("deposit")),Command->GetStringField(TEXT("expectedId")),C->Interaction->LootPart);
    }
    else if(Op==TEXT("lift") && PC->HasAuthority()) { if(auto D=APersonaTrialDirector::Get(GetWorld())) D->UseLift(C); }
    else if(Op==TEXT("board") && PC->HasAuthority())
    {
        FVector Base(0,0,-500); for(TActorIterator<APersonaHubObject> It(GetWorld());It;++It) if(It->Definition && It->Definition->Kind==EPersonaHubKind::Lift) Base=It->GetActorLocation();
        int32 Index=0; for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(!It->bNPC && !It->bOffline && It->IsAlive())
        { It->SetActorLocation(Base+FVector((Index%2)*140-70,(Index/2)*140-70,95),false,nullptr,ETeleportType::TeleportPhysics); It->GetCharacterMovement()->StopMovementImmediately(); ++Index; }
    }
    else if(Op==TEXT("finish_wave") && PC->HasAuthority())
    { for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->bNPC && It->IsAlive()) UGameplayStatics::ApplyDamage(*It,10000,PC,C,UDamageType::StaticClass()); }
    else if(Op==TEXT("kill_player") && PC->HasAuthority())
    { for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(auto P=It->GetPlayerState(); P && P->GetPlayerId()==Command->GetIntegerField(TEXT("player"))) UGameplayStatics::ApplyDamage(*It,10000,PC,C,UDamageType::StaticClass()); }
    else if(Op==TEXT("fixture") && PC->HasAuthority())
    {
        APersonaCharacter* Recipient=C;
        if(Command->HasField(TEXT("player"))) for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(auto S=It->GetPlayerState(); S && S->GetPlayerId()==Command->GetIntegerField(TEXT("player"))) Recipient=*It;
        FPersonaInventoryRecord R; R.Definition=TEXT("/Game/Persona/Items/")+Command->GetStringField(TEXT("definition")); R.Quantity=Command->GetIntegerField(TEXT("quantity"));
        if(Command->HasField(TEXT("id"))) R.Id=Command->GetStringField(TEXT("id"));
        if(Command->HasField(TEXT("containerState"))) R.ContainerState=Command->GetStringField(TEXT("containerState"));
        const auto At=Command->HasField(TEXT("x")) ? FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))) : Recipient->GetActorLocation()+FVector(100,0,50);
        auto P=UPersonaLoot::Spawn(GetWorld(),R,FTransform(At));
        if(P && Command->GetBoolField(TEXT("store"))) Recipient->Interaction->Store(P);
    }
    else if(Op==TEXT("gesture"))
    {
        C->Interaction->BeginDrop(); FTimerHandle H; TWeakObjectPtr<APersonaCharacter> Weak=C;
        GetWorld()->GetTimerManager().SetTimer(H,[Weak](){ if(Weak.IsValid()) Weak->Interaction->EndDrop(); },FMath::Clamp(float(Command->GetNumberField(TEXT("seconds"))),.01f,3.f),false);
    }
    else if(Op==TEXT("probe_gate"))
    {
        for(float X:{1400.f,1800.f,2200.f,2600.f,3000.f})
        {
            FHitResult Hit; FCollisionQueryParams Q(SCENE_QUERY_STAT(ProbeGate),true);
            const bool Blocked=GetWorld()->LineTraceSingleByChannel(Hit,FVector(X,-6600,-12500),FVector(X,-5400,-12500),ECC_Visibility,Q);
            UE_LOG(LogTemp,Display,TEXT("GATE_RAY x=%.0f blocked=%d actor=%s component=%s at=%s"),X,Blocked,*GetNameSafe(Hit.GetActor()),*GetNameSafe(Hit.GetComponent()),*Hit.ImpactPoint.ToString());
        }
    }
    else if (Op == TEXT("mode")) PC->PersonaMode(Command->GetIntegerField(TEXT("value")));
    else if (Op == TEXT("trial")) PC->PersonaTrial();
    else if (Op == TEXT("hub")) PC->PersonaHub();
    else if (Op == TEXT("npcs")) PC->PersonaNPCs(Command->GetIntegerField(TEXT("value")));
    else if (Op == TEXT("damage")) PC->ServerTestVitals(false);
    else if (Op == TEXT("food")) PC->ServerTestVitals(true);
    else if (Op == TEXT("interact")) C->Interaction->TryInteract();
    else if (Op == TEXT("slot")) C->Interaction->ServerSelectSlot(Command->GetIntegerField(TEXT("value")));
    else if (Op == TEXT("spin")) { SpinRate=Command->GetNumberField(TEXT("value")); MaxViewPositionError=0; MaxViewRotationError=0; ViewSamples=0; }
    else if (Op == TEXT("claim"))
    {
        // Deliberately bypass the local trace to exercise server rejection.
        const FString Name = Command->GetStringField(TEXT("actor"));
        for (TActorIterator<APersonaProp> It(GetWorld()); It; ++It)
            if (It->GetName() == Name) C->Interaction->ServerInteract(*It);
    }
    else if (Op == TEXT("throw")) C->Interaction->ServerRelease(true);
    else if (Op == TEXT("drop")) C->Interaction->ServerRelease(false);
    else if (Op == TEXT("leave")) GetGameInstance()->GetSubsystem<UPersonaOnline>()->Leave();
    else if (Op == TEXT("host")) GetGameInstance()->GetSubsystem<UPersonaOnline>()->Host();
    else if (Op == TEXT("find")) GetGameInstance()->GetSubsystem<UPersonaOnline>()->Find();
    else if (Op == TEXT("join")) GetGameInstance()->GetSubsystem<UPersonaOnline>()->Join(0);
    else if (Op == TEXT("panel")) PC->TogglePanel();
    else if (Op == TEXT("sprint")) C->SetSprintIntent(Command->GetBoolField(TEXT("value")));
    else if(Op==TEXT("key"))
    {
        const FKey Key(*Command->GetStringField(TEXT("key")));
        if(Command->HasField(TEXT("ui")) && Command->GetBoolField(TEXT("ui")) && FSlateApplication::IsInitialized())
        {
            const uint32 Code=Command->HasField(TEXT("code")) ? Command->GetIntegerField(TEXT("code")) : 0;
            const uint32 Character=Command->HasField(TEXT("character")) ? Command->GetIntegerField(TEXT("character")) : 0;
            const bool Repeat=Command->HasField(TEXT("repeat")) && Command->GetBoolField(TEXT("repeat"));
            if(!Command->HasField(TEXT("held")) || Command->GetBoolField(TEXT("held")))
                FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(Key,FModifierKeysState(),0,Repeat,Character,Code));
            if(!Command->HasField(TEXT("held")) || !Command->GetBoolField(TEXT("held")))
                FSlateApplication::Get().ProcessKeyUpEvent(FKeyEvent(Key,FModifierKeysState(),0,false,Character,Code));
        }
        else
        {
            if(!Command->HasField(TEXT("held")) || Command->GetBoolField(TEXT("held"))) PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Key,IE_Pressed,FPlatformTime::Cycles64()));
            if(!Command->HasField(TEXT("held")) || !Command->GetBoolField(TEXT("held"))) PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Key,IE_Released,FPlatformTime::Cycles64()));
        }
    }
    else if(Op==TEXT("focus_loot") || Op==TEXT("click_loot"))
    {
        TArray<UUserWidget*> Rows;
        UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Rows,UPersonaLootRow::StaticClass(),false);
        for(auto Row:Rows)
        {
            auto LootRow=Cast<UPersonaLootRow>(Row);
            if(!Row->GetParent() || Row->GetOwningPlayer()!=PC || LootRow->Target!=C->Interaction->LootTarget || LootRow->Part!=C->Interaction->LootPart) continue;
            if(Command->HasField(TEXT("expectedId")) && LootRow->ExpectedId!=Command->GetStringField(TEXT("expectedId"))) continue;
            TArray<UWidget*> Widgets; Row->WidgetTree->GetAllWidgets(Widgets);
            for(auto Widget:Widgets) if(auto Button=Cast<UButton>(Widget)) { if(Op==TEXT("click_loot")) Button->OnClicked.Broadcast(); else Button->SetKeyboardFocus(); return; }
        }
    }
    else if(Op==TEXT("clear_inventory") && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(!It->bNPC)
        {
            It->Interaction->CancelActions();
            const auto Slots=It->Interaction->Slots;
            for(auto Prop:Slots) if(Prop) { It->Interaction->Remove(Prop); Prop->Destroy(); }
        }
    }
    else if(Op==TEXT("open_loot"))
    {
        for(TActorIterator<AActor> It(GetWorld());It;++It)
            if(It->GetName()==Command->GetStringField(TEXT("actor"))) { const auto Hit=C->Interaction->TraceHit(); auto Hub=Cast<APersonaHubObject>(*It); C->Interaction->ServerInteract(*It,Hub ? Hub->HitPart(Hit.GetComponent()) : NAME_None); break; }
    }
    else if(Op==TEXT("hit_volumes"))
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->bNPC)
            for(auto Box:It->HitVolumes) if(Box) Box->SetHiddenInGame(!Command->GetBoolField(TEXT("value")));
    }
    else if(Op==TEXT("choose_trial") && PC->bTerminalOpen)
    {
        TArray<UUserWidget*> Panels; UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UPersonaPanel::StaticClass(),false);
        for(auto Panel:Panels)
        {
            TArray<UWidget*> Widgets; Panel->WidgetTree->GetAllWidgets(Widgets);
            if(auto D=APersonaTrialDirector::Get(GetWorld())) for(auto Trial:D->Trials) if(Trial && Trial->DisplayName.ToString()==Command->GetStringField(TEXT("name"))) CastChecked<UPersonaPanel>(Panel)->SelectTrial(Trial->TrialId);
            for(auto W:Widgets) if(auto B=Cast<UButton>(W); B && B->GetIsEnabled())
                if(auto Label=Cast<UTextBlock>(B->GetChildAt(0)); Label && Label->GetText().ToString()==TEXT("Принять испытание")) { B->OnClicked.Broadcast(); return; }
        }
    }
    else if(Op==TEXT("forest_path") && PC->HasAuthority())
    {
        ForestPath.Reset();
        const FVector Goal(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z")));
        if(auto Route=UNavigationSystemV1::FindPathToLocationSynchronously(this,C->GetActorLocation(),Goal,C); Route && Route->IsValid() && !Route->IsPartial()) ForestPath=Route->PathPoints;
    }
    else if(Op==TEXT("water_fixture") && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->PersistentId==Command->GetStringField(TEXT("id"))) It->Water=Command->GetNumberField(TEXT("water"));
    }
    else if(Op==TEXT("forest_fixture") && PC->HasAuthority())
    {
        auto D=APersonaTrialDirector::Get(GetWorld());
        if(!D || D->Run.Phase!=EPersonaTrialPhase::Forest) return;
        if(Command->HasField(TEXT("raid"))) D->Run.Forest.NextRaid=0;
        if(Command->HasField(TEXT("quiet"))) D->Run.Forest.NextRaid=D->Run.Forest.Elapsed+600;
        if(Command->HasField(TEXT("restock"))) for(auto& Pair:D->NorthHarvest) if(Pair.Value>0) Pair.Value=D->Run.Forest.Elapsed;
        for(TActorIterator<APersonaCharacter> It(GetWorld()); It; ++It)
            if(auto P=D->Run.Forest.Player(It->PersistentId); P && Command->HasField(TEXT("id")) && P->Id==Command->GetStringField(TEXT("id")))
            {
                if(Command->HasField(TEXT("water"))) It->Water=Command->GetNumberField(TEXT("water"));
                if(Command->HasField(TEXT("food"))) It->SetVitals(It->GetVitals()->GetHealth(),100,Command->GetNumberField(TEXT("food")));
            }
    }
    else if(Op==TEXT("vitals") && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)
            if((Command->HasField(TEXT("actor")) && It->GetName()==Command->GetStringField(TEXT("actor"))) ||
                (!Command->HasField(TEXT("actor")) && !It->bNPC))
            {
                if(!It->IsAlive()) It->ReviveAt(It->GetActorLocation()+FVector(0,0,100));
                It->SetMaxHealth(Command->GetNumberField(TEXT("health"))); It->SetVitals(Command->GetNumberField(TEXT("health")),100,100);
            }
    }
    else if((Op==TEXT("hit") || Op==TEXT("attack") || Op==TEXT("ai_pause")) && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)
            if(It->GetName()==Command->GetStringField(TEXT("actor")))
            {
                if(Op==TEXT("hit"))
                {
                    FHitResult Hit; Hit.BoneName=FName(*Command->GetStringField(TEXT("bone")));
                    Hit.ImpactPoint=It->GetMesh()->GetBoneLocation(Hit.BoneName);
                    UGameplayStatics::ApplyPointDamage(*It,Command->GetNumberField(TEXT("damage")),C->GetActorForwardVector(),Hit,PC,C,UDamageType::StaticClass());
                }
                else if(Op==TEXT("attack")) It->StartMeleeAttack(Command->GetIntegerField(TEXT("variant")));
                else if(auto AI=Cast<APersonaAIController>(It->Controller))
                {
                    if(Command->HasField(TEXT("seed"))) AI->SetTacticalSeed(Command->GetIntegerField(TEXT("seed")));
                    AI->StopMovement(); It->GetCharacterMovement()->StopMovementImmediately(); It->CancelMeleeAttack();
                    if(Command->GetBoolField(TEXT("paused"))) AI->BrainComponent->StopLogic(TEXT("Diagnostic fixture"));
                    else { AI->Target=nullptr; AI->bTargetVisible=false; AI->Senses->ForgetAll(); AI->BrainComponent->RestartLogic(); }
                }
            }
    }
    else if(Op==TEXT("obstacle") && PC->HasAuthority())
    {
        const FVector At(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z")));
        auto Wall=GetWorld()->SpawnActor<AStaticMeshActor>(At,FRotator::ZeroRotator);
        Wall->Tags.Add(TEXT("PersonaDiagnosticObstacle")); Wall->SetReplicates(true); Wall->SetReplicateMovement(true);
        auto Mesh=Wall->GetStaticMeshComponent(); Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Mesh->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Persona/Materials/M_Concrete.M_Concrete")));
        Mesh->SetCollisionProfileName(TEXT("BlockAll")); Mesh->SetIsReplicated(true);
        Wall->SetActorScale3D(FVector(Command->GetNumberField(TEXT("sx")),Command->GetNumberField(TEXT("sy")),Command->GetNumberField(TEXT("sz")))/100);
    }
    else if(Op==TEXT("clear_obstacles") && PC->HasAuthority())
    {
        for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It) if(It->ActorHasTag(TEXT("PersonaDiagnosticObstacle"))) It->Destroy();
    }
    else if(Op==TEXT("npc_crouch") && PC->HasAuthority())
    { for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->GetName()==Command->GetStringField(TEXT("actor"))) { if(Command->GetBoolField(TEXT("value"))) It->Crouch(); else It->UnCrouch(); } }
    else if(Op==TEXT("npc_move") && PC->HasAuthority())
    {
        for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It) if(It->bNPC && It->GetName()==Command->GetStringField(TEXT("actor")))
            if(auto AI=Cast<APersonaAIController>(It->Controller))
            {
                It->NPCMoveSpeed=Command->GetNumberField(TEXT("speed")); AI->SetFocus(C);
                AI->MoveToLocation(FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),It->GetActorLocation().Z),5,false);
            }
    }
    else if (Op == TEXT("crouch")) { if (Command->GetBoolField(TEXT("value"))) C->Crouch(); else C->UnCrouch(); }
    else if (Op == TEXT("jump"))
    {
        C->Jump();
        if (Command->HasField(TEXT("shotDelay")))
        {
            const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Artifacts/Previews")/(Role+TEXT("_game.png")));
            FTimerHandle Timer;
            GetWorld()->GetTimerManager().SetTimer(Timer,[Path] { FScreenshotRequest::RequestScreenshot(Path,true,false); },
                FMath::Clamp(Command->GetNumberField(TEXT("shotDelay")),.05,1.0),false);
        }
    }
    else if (Op == TEXT("noise")) UAISense_Hearing::ReportNoiseEvent(C, C->GetActorLocation(), 1.f, C, 2000, TEXT("Diagnostic"));
    else if (Op == TEXT("arms_offset")) C->FirstPersonArms->SetRelativeLocation(FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))));
    else if (Op == TEXT("place_npc") && PC->HasAuthority())
    {
        for (TActorIterator<APersonaCharacter> It(GetWorld()); It; ++It)
            if (It->bNPC && It->GetName() == Command->GetStringField(TEXT("actor")))
            {
                It->TeleportTo(FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))),
                    FRotator(0,Command->GetNumberField(TEXT("yaw")),0),false,true);
                if (auto AI = Cast<APersonaAIController>(It->GetController()))
                {
                    AI->StopMovement(); AI->Target = nullptr; AI->ClearFocus(EAIFocusPriority::Gameplay);
                    AI->SetControlRotation(FRotator(0,Command->GetNumberField(TEXT("yaw")),0));
                    AI->Senses->ForgetAll();
                }
            }
    }
    else if (Op == TEXT("move")) MoveInput = FVector(Command->GetNumberField(TEXT("x")), Command->GetNumberField(TEXT("y")), 0);
    else if (Op == TEXT("look")) PC->SetControlRotation(FRotator(Command->GetNumberField(TEXT("pitch")),Command->GetNumberField(TEXT("yaw")),0));
    else if (Op == TEXT("place") && PC->HasAuthority())
    {
        const int32 ID = Command->GetIntegerField(TEXT("player"));
        for (FConstPlayerControllerIterator It=GetWorld()->GetPlayerControllerIterator(); It; ++It)
        {
            auto Other = It->Get();
            if (Other->PlayerState && Other->PlayerState->GetPlayerId()==ID && Other->GetPawn())
            {
                Other->GetPawn()->TeleportTo(FVector(Command->GetNumberField(TEXT("x")),Command->GetNumberField(TEXT("y")),Command->GetNumberField(TEXT("z"))),
                    FRotator(0,Command->GetNumberField(TEXT("yaw")),0),false,true);
                if(auto Placed=Cast<APersonaCharacter>(Other->GetPawn())) { Placed->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));Placed->GetCharacterMovement()->StopMovementImmediately(); }
                const FRotator View(Command->GetNumberField(TEXT("pitch")),Command->GetNumberField(TEXT("yaw")),0);
                Other->SetControlRotation(View); Other->ClientSetRotation(View,true);
            }
        }
    }
    else if (Op == TEXT("shot"))
    {
        const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Artifacts/Previews")/(Role+TEXT("_game.png")));
        FScreenshotRequest::RequestScreenshot(Path, true, false);
    }
    else if (Op == TEXT("quit")) UKismetSystemLibrary::QuitGame(this,PC,EQuitPreference::Quit,false);
}
void UPersonaDiagnostics::Snapshot()
{
    auto Root = MakeShared<FJsonObject>();
    auto World=GetWorld();
    auto PC=GetGameInstance()->GetFirstLocalPlayerController();
    auto GS=World->GetGameState<APersonaGameState>();
    Root->SetStringField(TEXT("map"),World->GetMapName());
    if(auto P=APersonaProgression::Get(World)) {
        auto V=MakeShared<FJsonObject>();V->SetNumberField(TEXT("installed"),P->Installed);V->SetNumberField(TEXT("delivered"),P->Delivered);V->SetNumberField(TEXT("wins"),P->CasinoWins);V->SetStringField(TEXT("position"),P->GetActorLocation().ToString());
        if(PC && PC->HasAuthority()){const auto& R=P->State.Round;V->SetStringField(TEXT("round"),R.Id);V->SetNumberField(TEXT("step"),R.Step);V->SetBoolField(TEXT("done"),R.Done);V->SetStringField(TEXT("game"),R.Game);V->SetStringField(TEXT("owner"),R.Owner);V->SetNumberField(TEXT("escrow"),R.Escrow);V->SetStringField(TEXT("message"),R.Message);V->SetStringField(TEXT("reward"),P->State.RewardItem);}
        Root->SetObjectField(TEXT("progression"),V);
    }

    if(auto H=APersonaHeistDirector::Get(World))
    {
        auto V=MakeShared<FJsonObject>();V->SetNumberField(TEXT("recon"),H->Recon);V->SetBoolField(TEXT("vault"),H->Vault);V->SetBoolField(TEXT("breached"),H->Breached);V->SetBoolField(TEXT("cordon"),H->Cordon);V->SetBoolField(TEXT("police"),H->Police);V->SetStringField(TEXT("status"),H->Status);V->SetNumberField(TEXT("trainX"),H->TrainX);
        if(PC->HasAuthority()){V->SetNumberField(TEXT("elapsed"),H->State.Elapsed);V->SetNumberField(TEXT("callAt"),H->State.CallAt);V->SetNumberField(TEXT("policeAt"),H->State.PoliceAt);V->SetNumberField(TEXT("winningBox"),H->State.WinningBox);V->SetNumberField(TEXT("opened"),H->State.OpenedBoxes.Num());V->SetBoolField(TEXT("missed"),H->State.TrainMissed);V->SetBoolField(TEXT("stopped"),H->State.TrainStopped);V->SetStringField(TEXT("driver"),H->State.DriverId);}
        if(PC->HasAuthority())V->SetBoolField(TEXT("alarm"),H->State.Alarm);
        Root->SetObjectField(TEXT("heist"),V);
    }
    TArray<TSharedPtr<FJsonValue>> Cars,HeistPoints;
    for(TActorIterator<APersonaHeistVehicle>I(World);I;++I)
    {
        auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("id"),I->VehicleId);V->SetStringField(TEXT("actor"),I->GetName());V->SetStringField(TEXT("position"),I->GetActorLocation().ToString());V->SetStringField(TEXT("rotation"),I->GetActorRotation().ToString());V->SetStringField(TEXT("velocity"),I->GetVelocity().ToString());V->SetNumberField(TEXT("rpm"),I->RPM);V->SetNumberField(TEXT("gear"),I->Gear);V->SetNumberField(TEXT("mass"),I->GetMesh()->GetMass());V->SetBoolField(TEXT("engine"),I->Engine);V->SetBoolField(TEXT("handbrake"),I->Handbrake);V->SetBoolField(TEXT("owned"),I->Owned);V->SetBoolField(TEXT("locked"),I->Locked);V->SetBoolField(TEXT("mounted"),I->LiftMounted);V->SetBoolField(TEXT("physics"),I->GetMesh()->IsSimulatingPhysics());V->SetNumberField(TEXT("throttle"),I->Input.Throttle);V->SetNumberField(TEXT("clutch"),I->Input.Clutch);
        TArray<FName> Bones;I->GetMesh()->GetBoneNames(Bones);TArray<TSharedPtr<FJsonValue>> Names,WheelStates;
        for(auto Bone:Bones){auto B=MakeShared<FJsonObject>();B->SetStringField(TEXT("bone"),Bone.ToString());B->SetStringField(TEXT("position"),I->GetMesh()->GetBoneLocation(Bone).ToString());Names.Add(MakeShared<FJsonValueObject>(B));}V->SetArrayField(TEXT("bones"),Names);
        auto Movement=CastChecked<UChaosWheeledVehicleMovementComponent>(I->GetVehicleMovementComponent());
        for(int32 Index=0;Index<Movement->Wheels.Num();++Index){const auto& W=Movement->GetWheelState(Index);auto B=MakeShared<FJsonObject>();B->SetBoolField(TEXT("contact"),W.bInContact);B->SetStringField(TEXT("at"),W.ContactPoint.ToString());B->SetNumberField(TEXT("torque"),W.DriveTorque);B->SetNumberField(TEXT("spring"),W.SpringForce);WheelStates.Add(MakeShared<FJsonValueObject>(B));}V->SetArrayField(TEXT("wheels"),WheelStates);
        TArray<TSharedPtr<FJsonValue>> Occupants,Cargo;for(auto Rider:I->Seats)Occupants.Add(MakeShared<FJsonValueString>(GetNameSafe(Rider)));V->SetArrayField(TEXT("seats"),Occupants);
        for(const auto& Entry:I->Loot->Items){auto E=MakeShared<FJsonObject>();E->SetStringField(TEXT("id"),Entry.Id);E->SetStringField(TEXT("definition"),Entry.Definition);E->SetNumberField(TEXT("quantity"),Entry.Quantity);Cargo.Add(MakeShared<FJsonValueObject>(E));}V->SetArrayField(TEXT("cargo"),Cargo);
        if(PC->HasAuthority()){V->SetNumberField(TEXT("hackPhase"),I->HackPhase);V->SetNumberField(TEXT("hackStep"),I->HackStep);V->SetNumberField(TEXT("panelRevision"),I->PanelRevision);TArray<TSharedPtr<FJsonValue>> Seq;for(auto Value:I->HackSequence)Seq.Add(MakeShared<FJsonValueNumber>(Value));V->SetArrayField(TEXT("hackSequence"),Seq);}
        Cars.Add(MakeShared<FJsonValueObject>(V));
    }
    for(TActorIterator<APersonaHeistPoint>I(World);I;++I){auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("role"),I->PointRole.ToString());V->SetStringField(TEXT("actor"),I->GetName());V->SetNumberField(TEXT("index"),I->Index);V->SetStringField(TEXT("position"),I->GetActorLocation().ToString());V->SetBoolField(TEXT("open"),I->Open);HeistPoints.Add(MakeShared<FJsonValueObject>(V));}
    Root->SetArrayField(TEXT("vehicles"),Cars);Root->SetArrayField(TEXT("heistPoints"),HeistPoints);
    TArray<TSharedPtr<FJsonValue>> Tables;
    for(TActorIterator<APersonaCasinoTable>I(World);I;++I)
    {
        auto V=MakeShared<FJsonObject>();V->SetNumberField(TEXT("index"),I->TableIndex);V->SetStringField(TEXT("kind"),I->Kind.ToString());V->SetStringField(TEXT("game"),I->Game.ToString());V->SetStringField(TEXT("round"),I->RoundId);V->SetNumberField(TEXT("revision"),I->Revision);V->SetNumberField(TEXT("phase"),I->Phase);V->SetNumberField(TEXT("pot"),I->Pot);V->SetNumberField(TEXT("turn"),I->TurnSeat);V->SetStringField(TEXT("position"),I->GetActorLocation().ToString());V->SetNumberField(TEXT("remaining"),FMath::Max(0.f,I->Deadline-World->GetGameState()->GetServerWorldTimeSeconds()));
        TArray<TSharedPtr<FJsonValue>> Seats;for(const auto& P:I->VisiblePlayers){auto S=MakeShared<FJsonObject>();S->SetStringField(TEXT("id"),P.Id);S->SetNumberField(TEXT("seat"),P.Seat);S->SetBoolField(TEXT("ready"),P.Ready);S->SetBoolField(TEXT("inRound"),P.InRound);S->SetNumberField(TEXT("cards"),P.Cards);S->SetNumberField(TEXT("pending"),P.Pending);S->SetNumberField(TEXT("outcome"),P.Outcome);S->SetNumberField(TEXT("stack"),P.Stack);S->SetNumberField(TEXT("contribution"),P.Contribution);S->SetBoolField(TEXT("allIn"),P.AllIn);S->SetStringField(TEXT("lastAction"),P.LastAction);S->SetStringField(TEXT("name"),P.Name);Seats.Add(MakeShared<FJsonValueObject>(S));}V->SetArrayField(TEXT("seats"),Seats);V->SetNumberField(TEXT("duelStage"),I->DuelStage);V->SetStringField(TEXT("duelOwner"),I->DuelActiveOwner);V->SetNumberField(TEXT("duelEnd"),I->DuelStageEnd);V->SetNumberField(TEXT("diceEnd"),I->DiceRollEnd);V->SetStringField(TEXT("duelGun"),I->DuelWeaponPose().GetLocation().ToString());Tables.Add(MakeShared<FJsonValueObject>(V));
    }
    Root->SetArrayField(TEXT("tables"),Tables);
    TArray<TSharedPtr<FJsonValue>> TableObjects;
    for(TActorIterator<APersonaCasinoPiece> I(World);I;++I)if(I->Table || I->Cashier)
    {
        auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("actor"),I->GetName());V->SetStringField(TEXT("role"),I->PieceRole.ToString());V->SetNumberField(TEXT("seat"),I->Seat);V->SetNumberField(TEXT("table"),I->Table?I->Table->TableIndex:-1);V->SetNumberField(TEXT("value"),I->Value);V->SetNumberField(TEXT("amount"),I->Amount);V->SetStringField(TEXT("position"),I->Mesh->GetComponentLocation().ToString());
        V->SetNumberField(TEXT("publicFace"),I->PublicFace);V->SetStringField(TEXT("owner"),I->OwnerId);V->SetStringField(TEXT("mesh"),GetNameSafe(I->Mesh->GetStaticMesh()));V->SetStringField(TEXT("bottom"),(I->Mesh->Bounds.Origin-I->Mesh->Bounds.BoxExtent).ToString());V->SetStringField(TEXT("rotation"),I->Mesh->GetComponentRotation().ToString());
        FVector2D At;if(PC->ProjectWorldLocationToScreen(I->Mesh->GetComponentLocation(),At))if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel){int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=Pawn->Interaction->CasinoPanel->GetCachedGeometry().GetLocalSize();At*=Size/FVector2D(FMath::Max(1,X),FMath::Max(1,Y));V->SetNumberField(TEXT("x"),At.X);V->SetNumberField(TEXT("y"),At.Y);}
        TableObjects.Add(MakeShared<FJsonValueObject>(V));
    }
    Root->SetArrayField(TEXT("tableObjects"),TableObjects);
    TArray<TSharedPtr<FJsonValue>> TableTargets;
    if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel)
    {
        int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=Pawn->Interaction->CasinoPanel->GetCachedGeometry().GetLocalSize();
        auto Target=[&](int32 Table,int32 Seat,const FString& Name,FVector Point){FVector2D At;if(!PC->ProjectWorldLocationToScreen(Point,At))return;At*=Size/FVector2D(FMath::Max(1,X),FMath::Max(1,Y));auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("name"),Name);V->SetNumberField(TEXT("table"),Table);V->SetNumberField(TEXT("seat"),Seat);V->SetNumberField(TEXT("x"),At.X);V->SetNumberField(TEXT("y"),At.Y);TableTargets.Add(MakeShared<FJsonValueObject>(V));};
        for(TActorIterator<APersonaCasinoTable>I(World);I;++I)for(int32 Seat=0;Seat<4;++Seat){Target(I->TableIndex,Seat,TEXT("rack"),I->GetActorTransform().TransformPosition(I->RackPoint(Seat)));Target(I->TableIndex,Seat,TEXT("wager"),I->GetActorTransform().TransformPosition(I->WagerPoint(Seat)));Target(I->TableIndex,Seat,TEXT("dealer"),I->Dealer->GetComponentLocation()+FVector(0,0,120));Target(I->TableIndex,Seat,TEXT("muck"),I->GetActorTransform().TransformPosition(FVector(0,-62,82.2f)));}
        for(TActorIterator<APersonaCasinoCashier>I(World);I;++I){Target(-1,-1,TEXT("cashier"),I->GetActorTransform().TransformPosition(I->CounterOffset));Target(-1,-1,TEXT("clerk"),I->Clerk->GetSocketLocation(TEXT("spine_02")));}
    }
    Root->SetArrayField(TEXT("tableTargets"),TableTargets);
    if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel && Pawn->Interaction->CasinoPanel->CashierMode){auto Panel=Pawn->Interaction->CasinoPanel;auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("dialog"),Panel->DialogKind);V->SetBoolField(TEXT("waiting"),Panel->WaitingTable);V->SetStringField(TEXT("hover"),Panel->HoverPiece?Panel->HoverPiece->PieceRole.ToString():FString());V->SetStringField(TEXT("drag"),Panel->DragPiece?Panel->DragPiece->PieceRole.ToString():FString());V->SetNumberField(TEXT("amount"),Panel->SelectedAmount);V->SetNumberField(TEXT("epoch"),Panel->DragEpoch);Root->SetObjectField(TEXT("cashierUI"),V);}
    if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel && (Pawn->Interaction->CasinoPanel->TableMode || Pawn->Interaction->CasinoPanel->CashierMode))
    {
        auto Panel=Pawn->Interaction->CasinoPanel;TArray<TSharedPtr<FJsonValue>> Buttons;
        auto SessionButtons=Panel->DialogKind.IsEmpty()?Panel->TableButtons:Panel->DialogButtons;if(Panel->DialogKind.IsEmpty())SessionButtons.Append(Panel->ExchangeControls);for(auto Button:SessionButtons)if(Button && Button->GetVisibility()!=ESlateVisibility::Collapsed)
        {
            const auto G=Button->GetCachedGeometry();const auto At=Panel->GetCachedGeometry().AbsoluteToLocal(G.LocalToAbsolute(G.GetLocalSize()*.5f));auto B=MakeShared<FJsonObject>();B->SetBoolField(TEXT("enabled"),Button->Control && Button->Control->GetIsEnabled());B->SetStringField(TEXT("label"),Button->Caption?Button->Caption->GetText().ToString():FString());B->SetStringField(TEXT("action"),Button->Action);B->SetNumberField(TEXT("value"),Button->Value);B->SetNumberField(TEXT("x"),At.X);B->SetNumberField(TEXT("y"),At.Y);B->SetNumberField(TEXT("width"),G.GetLocalSize().X);Buttons.Add(MakeShared<FJsonValueObject>(B));
        }
        Root->SetArrayField(TEXT("casinoButtons"),Buttons);
    }
    if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel && Pawn->Interaction->CasinoPanel->TableMode){auto CP=Pawn->Interaction->CasinoPanel;auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("id"),CP->RoundId);V->SetNumberField(TEXT("revision"),CP->Step);V->SetStringField(TEXT("mode"),CP->AmountMode);V->SetBoolField(TEXT("waiting"),CP->WaitingTable);V->SetBoolField(TEXT("inspect"),CP->InspectCards);V->SetStringField(TEXT("hover"),CP->HoverPiece?CP->HoverPiece->GetName():FString());V->SetStringField(TEXT("pointer"),CP->TablePointer.ToString());V->SetBoolField(TEXT("look"),CP->TableLook);V->SetBoolField(TEXT("publicInspect"),CP->InspectPublic);V->SetStringField(TEXT("inspectionMin"),CP->InspectionMin.ToString());V->SetStringField(TEXT("inspectionMax"),CP->InspectionMax.ToString());V->SetStringField(TEXT("title"),CP->InspectionTitle.ToString());V->SetStringField(TEXT("playerTitle"),CP->InspectionPlayerTitle.ToString());V->SetStringField(TEXT("hint"),CP->SessionHint?CP->SessionHint->GetText().ToString():FString());V->SetStringField(TEXT("status"),CP->SessionStatus?CP->SessionStatus->GetText().ToString():FString());V->SetStringField(TEXT("feedback"),CP->TableResponse?CP->TableResponse->GetText().ToString():FString());TArray<TSharedPtr<FJsonValue>> Preview;for(auto Mesh:CP->InspectionMeshes)if(IsValid(Mesh)){auto B=MakeShared<FJsonObject>();B->SetStringField(TEXT("mesh"),GetNameSafe(Mesh->GetStaticMesh()));B->SetBoolField(TEXT("visible"),Mesh->IsVisible());B->SetStringField(TEXT("rotation"),Mesh->GetComponentRotation().ToString());Preview.Add(MakeShared<FJsonValueObject>(B));}V->SetArrayField(TEXT("preview"),Preview);V->SetStringField(TEXT("dialog"),CP->DialogKind);if(CP->TableData)V->SetObjectField(TEXT("view"),CP->TableData);
        if(CP->InspectPublic && CP->TableData && CP->TableData->GetStringField(TEXT("game"))==TEXT("roulette")){TArray<TSharedPtr<FJsonValue>> Cells;int32 X,Y;PC->GetViewportSize(X,Y);const FVector2D Scale=CP->GetCachedGeometry().GetLocalSize()/FVector2D(X,Y);for(int32 Choice=0;Choice<=40;++Choice){const FVector Centre=Choice==0?FVector(-47,0,.7f):Choice<=36?FVector(-40+(Choice-1)/3*6.9f,10-(Choice-1)%3*10,.7f):FVector(-30+(Choice-37)*19,19,.7f);FVector2D At;if(PC->ProjectWorldLocationToScreen(CP->InspectionTransform.TransformPosition(Centre),At)){At*=Scale;auto B=MakeShared<FJsonObject>();B->SetNumberField(TEXT("value"),Choice);B->SetNumberField(TEXT("x"),At.X);B->SetNumberField(TEXT("y"),At.Y);Cells.Add(MakeShared<FJsonValueObject>(B));}}V->SetArrayField(TEXT("rouletteCells"),Cells);}
        Root->SetObjectField(TEXT("tableUI"),V);}

    TArray<TSharedPtr<FJsonValue>> CardFaces;for(TActorIterator<APersonaCasinoPiece>I(World);I;++I)if(I->PieceRole==TEXT("Card")){auto V=MakeShared<FJsonObject>();V->SetNumberField(TEXT("table"),I->Table?I->Table->TableIndex:-1);V->SetStringField(TEXT("owner"),I->OwnerId);V->SetStringField(TEXT("actor"),I->GetName());V->SetStringField(TEXT("position"),I->GetActorLocation().ToString());V->SetNumberField(TEXT("index"),I->Value);V->SetNumberField(TEXT("seat"),I->Seat);V->SetNumberField(TEXT("public"),I->PublicFace);V->SetNumberField(TEXT("private"),I->PrivateFace);CardFaces.Add(MakeShared<FJsonValueObject>(V));}Root->SetArrayField(TEXT("cardFaces"),CardFaces);
    if(auto Pawn=Cast<APersonaCharacter>(PC->GetPawn());Pawn && Pawn->Interaction->CasinoPanel && Pawn->Interaction->CasinoPanel->LockMode){auto CP=Pawn->Interaction->CasinoPanel;auto V=MakeShared<FJsonObject>();V->SetStringField(TEXT("id"),CP->RoundId);V->SetNumberField(TEXT("phase"),CP->LockPhase);V->SetNumberField(TEXT("angle"),CP->PickAngle);V->SetNumberField(TEXT("turn"),CP->PlugTurn);V->SetNumberField(TEXT("strain"),CP->LockStrain);V->SetNumberField(TEXT("clock"),CP->LockClock);Root->SetObjectField(TEXT("lock"),V);}
    Root->SetStringField(TEXT("utc"),FDateTime::UtcNow().ToIso8601());
    Root->SetStringField(TEXT("captureDirectory"),CaptureDirectory); Root->SetBoolField(TEXT("recording"),CaptureDuration>0); Root->SetNumberField(TEXT("captureFrames"),CaptureTimes.Num());
    Root->SetStringField(TEXT("status"),CastChecked<UPersonaGameInstance>(GetGameInstance())->Status);
    Root->SetNumberField(TEXT("netMode"),World->GetNetMode());
    auto Battle=GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>();auto BS=APersonaBattleState::Get(World);auto BState=MakeShared<FJsonObject>();
    BState->SetNumberField(TEXT("phase"),int32(BS ? BS->Phase : Battle->Phase));BState->SetNumberField(TEXT("localPhase"),int32(Battle->Phase));
    BState->SetStringField(TEXT("match"),Battle->Ticket.Match);BState->SetStringField(TEXT("owner"),Battle->Owner());
    BState->SetNumberField(TEXT("journal"),Battle->Journal ? int32(Battle->Journal->Phase) : -1);BState->SetNumberField(TEXT("team"),Battle->Journal ? Battle->Journal->LocalTeam : -1);
    BState->SetBoolField(TEXT("open"),BS && BS->Open);BState->SetNumberField(TEXT("ready"),BS ? BS->Ready : 0);BState->SetNumberField(TEXT("winner"),BS ? BS->Winner : -1);
    BState->SetStringField(TEXT("message"),BS ? BS->Status : FString());
    TArray<TSharedPtr<FJsonValue>> Listing;
    for(const auto& L:Battle->Listings) { auto R=MakeShared<FJsonObject>();R->SetStringField(TEXT("owner"),L.Owner);R->SetStringField(TEXT("sector"),L.Sector);R->SetNumberField(TEXT("players"),L.Players);Listing.Add(MakeShared<FJsonValueObject>(R)); }
    BState->SetArrayField(TEXT("listings"),Listing);
    TArray<TSharedPtr<FJsonValue>> Platforms;if(auto A=APersonaBattleArena::Get(World)) { BState->SetNumberField(TEXT("halfExtent"),A->HalfExtent);for(auto P:A->Platforms) if(P) Platforms.Add(MakeShared<FJsonValueString>(P->GetActorLocation().ToString())); }
    BState->SetArrayField(TEXT("platforms"),Platforms);Root->SetObjectField(TEXT("battle"),BState);
    Root->SetNumberField(TEXT("localPlayer"),PC->PlayerState ? PC->PlayerState->GetPlayerId() : -1);
    auto GamePC = Cast<APersonaPlayerController>(PC);
    Root->SetBoolField(TEXT("hudInViewport"),GamePC && GamePC->IsPanelInViewport());
    Root->SetBoolField(TEXT("terminalOpen"),GamePC && GamePC->bTerminalOpen);
    TArray<UUserWidget*> Menus;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Menus,UPersonaMenu::StaticClass(),true);
    Root->SetBoolField(TEXT("pauseOpen"),Menus.ContainsByPredicate([](auto W){return CastChecked<UPersonaMenu>(W)->bInGame && W->IsInViewport();}));
    TArray<UUserWidget*> Panels;UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this,Panels,UPersonaPanel::StaticClass(),false);
    for(auto W:Panels)
    {
        auto Panel=CastChecked<UPersonaPanel>(W);auto UI=MakeShared<FJsonObject>();
        TArray<TSharedPtr<FJsonValue>> Trials;for(auto Id:Panel->TrialIds) Trials.Add(MakeShared<FJsonValueString>(Id.ToString()));UI->SetArrayField(TEXT("trials"),Trials);
        UI->SetStringField(TEXT("selected"),Panel->SelectedTrial.ToString());UI->SetNumberField(TEXT("icons"),Panel->FindsRow->GetChildrenCount());
        TArray<TSharedPtr<FJsonValue>> Rows;
        for(auto Child:Panel->TrialList->GetAllChildren()) if(auto Row=Cast<UPersonaTrialRow>(Child))
        {
            auto Info=MakeShared<FJsonObject>();Info->SetStringField(TEXT("id"),Row->TrialId.ToString());Info->SetStringField(TEXT("widget"),Row->GetName());Info->SetStringField(TEXT("title"),Row->Title);
            const auto& G=Row->GetCachedGeometry();Info->SetNumberField(TEXT("y"),G.LocalToAbsolute(FVector2D::ZeroVector).Y);Info->SetNumberField(TEXT("bottom"),G.LocalToAbsolute(G.GetLocalSize()).Y);Info->SetNumberField(TEXT("height"),G.GetLocalSize().Y);
            TArray<UWidget*> Widgets;Row->WidgetTree->GetAllWidgets(Widgets);
            for(auto Widget:Widgets) if(auto Label=Cast<UTextBlock>(Widget)) Info->SetNumberField(TEXT("textHeight"),Label->GetDesiredSize().Y);
            Rows.Add(MakeShared<FJsonValueObject>(Info));
        }
        UI->SetArrayField(TEXT("trialRows"),Rows);UI->SetStringField(TEXT("panelSize"),Panel->GetCachedGeometry().GetLocalSize().ToString());
        UI->SetBoolField(TEXT("acceptEnabled"),Panel->AcceptTrialButton->GetIsEnabled());
        UI->SetNumberField(TEXT("adminItems"),Panel->ItemPaths.Num());UI->SetStringField(TEXT("console"),Panel->ConsoleOutput->GetText().ToString());
        UI->SetNumberField(TEXT("adminPages"),Panel->AdminPages->GetChildrenCount());UI->SetNumberField(TEXT("adminPage"),Panel->AdminPages->GetActiveWidgetIndex());
        UI->SetStringField(TEXT("adminStatus"),Panel->AdminStatus->GetText().ToString());UI->SetStringField(TEXT("adminResult"),GamePC?GamePC->AdminResult:FString());
        UI->SetNumberField(TEXT("adminTrials"),Panel->AdminTrialIds.Num());
        UI->SetStringField(TEXT("adminFrameSize"),Panel->AdminFrame->GetCachedGeometry().GetLocalSize().ToString());
        Root->SetObjectField(TEXT("ui"),UI);
    }
    Root->SetStringField(TEXT("viewPosition"),PC->PlayerCameraManager->GetCameraLocation().ToString());
    TArray<TSharedPtr<FJsonValue>> Waypoints;
    for(const FVector& Point:ForestPath) Waypoints.Add(MakeShared<FJsonValueString>(Point.ToString()));
    Root->SetArrayField(TEXT("forestPath"),Waypoints);
    Root->SetBoolField(TEXT("arenaClientReady"),GamePC && GamePC->bArenaReady);
    if(auto D=APersonaTrialDirector::Get(World))
    {
        auto Run=MakeShared<FJsonObject>(); Run->SetStringField(TEXT("id"),D->Run.Id); Run->SetStringField(TEXT("trialId"),D->Run.TrialId.ToString());
        int VisibleShutters=0;for(auto Part:D->Cabin) if(Part->IsVisible()) ++VisibleShutters;
        Run->SetNumberField(TEXT("visibleShutters"),VisibleShutters);Run->SetNumberField(TEXT("doorOpening"),D->DoorOpening);
        Run->SetStringField(TEXT("details"),D->TrialDetails(D->Run.TrialId));
        Run->SetNumberField(TEXT("phase"),int(D->Run.Phase)); Run->SetNumberField(TEXT("lift"),int(D->Run.Lift));
        if(D->Run.TrialId==PersonaForest::TrialId)
        {
            const auto& F=D->Run.Forest;
            Run->SetStringField(TEXT("center"),F.Center.ToString()); Run->SetStringField(TEXT("case"),F.CasePosition.ToString());
            Run->SetStringField(TEXT("carrier"),F.Carrier); Run->SetNumberField(TEXT("elapsed"),F.Elapsed);
            TArray<TSharedPtr<FJsonValue>> People;
            for(const auto& P:F.Players)
            {
                auto V=MakeShared<FJsonObject>(); V->SetStringField(TEXT("id"),P.Id); V->SetBoolField(TEXT("hasMap"),P.HasMap);
                V->SetNumberField(TEXT("outcome"),int(P.Outcome)); V->SetNumberField(TEXT("seconds"),P.Seconds);
                People.Add(MakeShared<FJsonValueObject>(V));
            }
            Run->SetArrayField(TEXT("forestPlayers"),People);
            int32 SurveyCells=0; for(const auto& T:D->NorthAtlas.Tiles) SurveyCells+=FMath::CountBits64(T.Seen);
            Run->SetNumberField(TEXT("surveyCells"),SurveyCells);
            Run->SetNumberField(TEXT("generation"),F.Generation); Run->SetNumberField(TEXT("cooldown"),D->ForestAvailableAt);
            Run->SetNumberField(TEXT("seed"),D->Run.Seed); Run->SetNumberField(TEXT("archivedDrops"),D->NorthDrops.Num());
            TArray<TSharedPtr<FJsonValue>> Sites;
            for(TActorIterator<APersonaForestNode> It(World);It;++It)
            {
                auto Node=MakeShared<FJsonObject>(); Node->SetStringField(TEXT("actor"),It->GetName());Node->SetStringField(TEXT("position"),It->GetActorLocation().ToString());
                Node->SetNumberField(TEXT("kind"),int(It->Kind)); Sites.Add(MakeShared<FJsonValueObject>(Node));
            }
            Run->SetArrayField(TEXT("sites"),Sites);
        }
        Run->SetNumberField(TEXT("wave"),D->Run.Wave); Run->SetNumberField(TEXT("remainingNPC"),D->RemainingNPC); Run->SetBoolField(TEXT("loaded"),D->ArenaReady());
        Run->SetNumberField(TEXT("difficultyPlayers"),D->Run.DifficultyPlayers); Run->SetNumberField(TEXT("pendingNPC"),D->Run.PendingNPC);
        Run->SetNumberField(TEXT("spawnedNPC"),D->Run.SpawnedNPC);
        Run->SetNumberField(TEXT("respect"),D->Run.Respect); Run->SetNumberField(TEXT("penalty"),D->Run.Penalty); Run->SetNumberField(TEXT("bonus"),D->Run.Bonus);
        Run->SetBoolField(TEXT("rewarded"),D->Run.Rewarded); Run->SetBoolField(TEXT("departed"),D->Run.Departed);
        Run->SetNumberField(TEXT("remaining"),FMath::Max(0.f,D->PhaseEnd-(GS ? GS->GetServerWorldTimeSeconds() : World->GetTimeSeconds())));
        Run->SetNumberField(TEXT("progress"),D->Run.LiftProgress); Run->SetNumberField(TEXT("cargo"),D->Run.Cargo.Num()); Run->SetNumberField(TEXT("passengers"),D->Run.Passengers.Num());
        Root->SetObjectField(TEXT("run"),Run);
    }
    auto Saves = GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();
    Root->SetStringField(TEXT("sector"),Saves->Active ? Saves->Active->Slot : TEXT(""));
    Root->SetBoolField(TEXT("adminUsed"),Saves->Active && Saves->Active->AdminUsed);
    Root->SetNumberField(TEXT("saveVersion"),Saves->Active ? Saves->Active->Version : 0);
    Root->SetBoolField(TEXT("panelOpen"),GamePC && GamePC->IsPanelOpen());
    Root->SetStringField(TEXT("saveError"),Saves->LastError);
    Root->SetNumberField(TEXT("sessions"),GetGameInstance()->GetSubsystem<UPersonaOnline>()->Results.Num());
    Root->SetBoolField(TEXT("onlineBusy"),GetGameInstance()->GetSubsystem<UPersonaOnline>()->bBusy);
    Root->SetNumberField(TEXT("viewSamples"),ViewSamples);
    Root->SetNumberField(TEXT("maxViewPositionError"),MaxViewPositionError);
    Root->SetNumberField(TEXT("maxViewRotationError"),MaxViewRotationError);
    Root->SetNumberField(TEXT("frameMs"),FApp::GetDeltaTime()*1000);
    Root->SetNumberField(TEXT("gameThreadMs"),FPlatformTime::ToMilliseconds(GGameThreadTime));
    Root->SetNumberField(TEXT("renderThreadMs"),FPlatformTime::ToMilliseconds(GRenderThreadTime));
    Root->SetNumberField(TEXT("gpuMs"),GDynamicRHI ? FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()) : 0);
    Root->SetNumberField(TEXT("screenPercentage"),IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))->GetFloat());
    Root->SetNumberField(TEXT("npcCount"),GS ? GS->NPCCount : -1);
    Root->SetNumberField(TEXT("mode"),GS ? static_cast<int32>(GS->Mode) : -1);
    if (auto Viewport = GetGameInstance()->GetGameViewportClient(); Viewport && Viewport->Viewport)
    {
        const FIntPoint Size = Viewport->Viewport->GetSizeXY();
        Root->SetNumberField(TEXT("viewportWidth"), Size.X);
        Root->SetNumberField(TEXT("viewportHeight"), Size.Y);
    }
    if (auto Driver=World->GetNetDriver())
    {
        Driver->bCollectNetStats = true;
        Root->SetStringField(TEXT("driver"),Driver->GetClass()->GetName());
        Root->SetNumberField(TEXT("inBytesSec"),Driver->InBytesPerSecond);
        Root->SetNumberField(TEXT("outBytesSec"),Driver->OutBytesPerSecond);
#if DO_ENABLE_NET_TEST
        Root->SetNumberField(TEXT("packetLagMs"),Driver->PacketSimulationSettings.PktLag);
        Root->SetNumberField(TEXT("packetLossPercent"),Driver->PacketSimulationSettings.PktLoss);
#endif
    }
    if (auto Nav=FNavigationSystem::GetCurrent<UNavigationSystemV1>(World))
    {
        Root->SetBoolField(TEXT("navReady"),Nav->GetDefaultNavDataInstance(FNavigationSystem::DontCreate)!=nullptr);
        FNavLocation Point;
        Root->SetBoolField(TEXT("navProjected"),Nav->ProjectPointToNavigation(FVector(1800,0,100),Point,FVector(1600,1600,1000)));
        Root->SetBoolField(TEXT("navBuilding"),Nav->IsNavigationBuildInProgress());
        if (auto Data=Cast<ARecastNavMesh>(Nav->GetDefaultNavDataInstance(FNavigationSystem::DontCreate)))
        {
            Root->SetNumberField(TEXT("navTiles"),Data->GetNumActiveTiles());
            Root->SetStringField(TEXT("navBounds"),Data->GetNavMeshBounds().ToString());
        }
    }
    TArray<TSharedPtr<FJsonValue>> Players, Props, Doors;
    for (TActorIterator<APersonaCharacter> It(World); It; ++It)
    {
        auto Item=MakeShared<FJsonObject>();
        auto State=It->GetPlayerState<APersonaPlayerState>();
        Item->SetStringField(TEXT("actor"),It->GetName());
        Item->SetNumberField(TEXT("id"),State ? State->GetPlayerId() : -1);
        Item->SetBoolField(TEXT("npc"),It->bNPC);
        Item->SetBoolField(TEXT("adminGod"),It->bAdminGod);Item->SetBoolField(TEXT("adminFly"),It->bAdminFly);Item->SetBoolField(TEXT("adminVitals"),It->bAdminFreezeVitals);
        Item->SetBoolField(TEXT("offline"),It->bOffline);
        Item->SetBoolField(TEXT("dead"),It->bDead); Item->SetBoolField(TEXT("spectator"),It->bSpectator); Item->SetBoolField(TEXT("transit"),It->bTransit);
        Item->SetBoolField(TEXT("climbing"),It->Traversal.Active);
        Item->SetStringField(TEXT("climbEnd"),It->Traversal.End.ToString());
        Item->SetStringField(TEXT("climbFailure"),CastChecked<UPersonaMovement>(It->GetCharacterMovement())->TraversalFailure);
        Item->SetNumberField(TEXT("corpseFrameBones"),It->CorpseFrame.Pose.Num());
        Item->SetNumberField(TEXT("corpsePoseBones"),It->CorpsePose.Num());
        Item->SetNumberField(TEXT("displayCorpseBones"),It->DisplayCorpsePose.Num());
        Item->SetBoolField(TEXT("meshAttached"),It->GetMesh()->GetAttachParent()==It->GetRootComponent());
        Item->SetBoolField(TEXT("meshSimulating"),It->GetMesh()->IsAnySimulatingPhysics());
        Item->SetBoolField(TEXT("ragdoll"),It->bRagdollStarted);
        Item->SetStringField(TEXT("pelvis"),It->GetMesh()->GetBoneLocation(TEXT("pelvis")).ToString());
        Item->SetStringField(TEXT("meshPosition"),It->GetMesh()->GetComponentLocation().ToString());
        Item->SetStringField(TEXT("rootPosition"),It->GetMesh()->GetBoneLocation(TEXT("root")).ToString());
        Item->SetStringField(TEXT("velocity"),It->GetVelocity().ToString());
        Item->SetNumberField(TEXT("yaw"),It->GetActorRotation().Yaw);
        Item->SetStringField(TEXT("footR"),It->GetMesh()->GetBoneLocation(TEXT("foot_r")).ToString());
        Item->SetNumberField(TEXT("corpseSequence"),It->CorpseFrame.Sequence);
        Item->SetNumberField(TEXT("corpseBuffer"),It->CorpseFrames.Num());
        Item->SetNumberField(TEXT("bodySpeed"),It->GetMesh()->GetPhysicsLinearVelocity(TEXT("pelvis")).Size());
        if(It->bDead)
        {
            Item->SetStringField(TEXT("deathBone"),It->DeathState.Bone.ToString());
            Item->SetNumberField(TEXT("bodyMass"),It->GetMesh()->GetMass());
            Item->SetNumberField(TEXT("bodyRestTime"),It->CorpseRestTime());
            Item->SetNumberField(TEXT("ragdollStartPoseErrorCm"),It->RagdollStartPoseError);
            Item->SetNumberField(TEXT("ragdollStartAngleErrorDegrees"),It->RagdollStartAngleError);
            float Stretch=0; FName StretchBone; const auto Pose=It->CaptureCorpsePose(); const auto& Ref=It->GetMesh()->GetSkeletalMeshAsset()->GetRefSkeleton();
            for(int32 I=1;I<Pose.Num();++I) if(Ref.GetBoneName(I)!=TEXT("pelvis"))
            {
                const float Error=FVector::Distance(Pose[I].GetLocation(),Ref.GetRefBonePose()[I].GetLocation());
                if(Error>Stretch) { Stretch=Error; StretchBone=Ref.GetBoneName(I); }
            }
            Item->SetNumberField(TEXT("boneStretch"),Stretch);
            Item->SetStringField(TEXT("stretchBone"),StretchBone.ToString());
            Item->SetStringField(TEXT("bodyMeshWorld"),It->GetMesh()->GetComponentTransform().ToString());
            TArray<TSharedPtr<FJsonValue>> Bodies;
            for(const auto& Motion:It->CaptureBodyMotion())
            {
                auto Body=MakeShared<FJsonObject>(); Body->SetStringField(TEXT("bone"),Motion.Bone.ToString());
                Body->SetNumberField(TEXT("speed"),Motion.Linear.Size()); Body->SetNumberField(TEXT("spin"),Motion.Angular.Size());
                Body->SetStringField(TEXT("position"),Motion.Transform.GetLocation().ToString());
                Bodies.Add(MakeShared<FJsonValueObject>(Body));
            }
            Item->SetArrayField(TEXT("bodyMotion"),Bodies);
            FHitResult Floor; FCollisionQueryParams Q(SCENE_QUERY_STAT(CorpseDiagnosticSupport),false,*It);
            const FVector At=It->GetMesh()->GetBoneLocation(TEXT("pelvis"));
            World->LineTraceSingleByChannel(Floor,At,At-FVector(0,0,55),ECC_Visibility,Q);
            Item->SetStringField(TEXT("bodySupport"),GetNameSafe(Floor.GetActor())); Item->SetNumberField(TEXT("bodySupportNormal"),Floor.ImpactNormal.Z);
        }
        Item->SetNumberField(TEXT("shotSound"),It->Weapon->LastSoundVariant);
        Item->SetStringField(TEXT("fireReason"),It->Weapon->LastFireReason);
        Item->SetStringField(TEXT("deferredWeaponAction"),It->Weapon->DeferredAction());
        Item->SetNumberField(TEXT("shotsFired"),It->Weapon->ShotsFired);
        Item->SetNumberField(TEXT("hitVolumeCount"),It->HitVolumes.Num());
        TArray<TSharedPtr<FJsonValue>> Pellets;
        for(const auto& H:It->Weapon->LastPelletHits)
        {
            auto P=MakeShared<FJsonObject>(); P->SetStringField(TEXT("actor"),GetNameSafe(H.GetActor()));
            P->SetStringField(TEXT("bone"),H.BoneName.ToString()); P->SetBoolField(TEXT("blocked"),H.bBlockingHit);
            P->SetStringField(TEXT("end"),(H.bBlockingHit ? H.ImpactPoint : H.TraceEnd).ToString());
            Pellets.Add(MakeShared<FJsonValueObject>(P));
        }
        Item->SetArrayField(TEXT("pellets"),Pellets);
        Item->SetNumberField(TEXT("nearMisses"),It->Weapon->NearMissCount);
        Item->SetNumberField(TEXT("bodyImpacts"),It->Weapon->BodyImpactCount);
        Item->SetNumberField(TEXT("wallImpacts"),It->Weapon->WallImpactCount);
        if(It->IsLocallyControlled())
        {
            const auto Hit=It->Interaction->TraceHit(); auto Hub=Cast<APersonaHubObject>(Hit.GetActor());
            Item->SetStringField(TEXT("interactionActor"),GetNameSafe(Hit.GetActor()));
            Item->SetStringField(TEXT("interactionPart"),Hub ? Hub->HitPart(Hit.GetComponent()).ToString() : TEXT("None"));
        }
        Item->SetNumberField(TEXT("poseBones"),It->CorpsePose.Num()); Item->SetNumberField(TEXT("maxHealth"),It->GetVitals()->GetMaxHealth());
        Item->SetNumberField(TEXT("weaponAction"),int(It->Weapon->Action)); Item->SetNumberField(TEXT("throwAlpha"),It->Interaction->ThrowAlpha());
        Item->SetNumberField(TEXT("corpseLoot"),It->Loot->Items.Num()); Item->SetStringField(TEXT("lootTarget"),GetNameSafe(It->Interaction->LootTarget)); Item->SetStringField(TEXT("lootPart"),It->Interaction->LootPart.ToString());
        TArray<TSharedPtr<FJsonValue>> BodyLoot;
        for(const auto& R:It->Loot->AllItems()) { auto Entry=MakeShared<FJsonObject>(); Entry->SetStringField(TEXT("id"),R.Id); Entry->SetStringField(TEXT("definition"),R.Definition); Entry->SetNumberField(TEXT("quantity"),R.Quantity); BodyLoot.Add(MakeShared<FJsonValueObject>(Entry)); }
        Item->SetArrayField(TEXT("lootItems"),BodyLoot);
        Item->SetStringField(TEXT("persistentId"),It->PersistentId);Item->SetNumberField(TEXT("casinoTable"),It->CasinoTable?It->CasinoTable->TableIndex:-1);Item->SetNumberField(TEXT("casinoSeat"),It->CasinoSeat);
        Item->SetNumberField(TEXT("carryAlpha"),It->CarryAlpha);
        Item->SetNumberField(TEXT("team"),State ? State->Team : -1);
        Item->SetBoolField(TEXT("ready"),State && State->bReady);
        Item->SetNumberField(TEXT("health"),It->GetVitals()->GetHealth());
        Item->SetNumberField(TEXT("stamina"),It->GetVitals()->GetStamina());
        Item->SetNumberField(TEXT("hunger"),It->GetVitals()->GetHunger()); Item->SetNumberField(TEXT("water"),It->Water); Item->SetBoolField(TEXT("dry"),It->bDryCollapse); Item->SetBoolField(TEXT("mapOpen"),It->bFieldMapOpen);
        Item->SetNumberField(TEXT("speed"),It->GetVelocity().Size2D());
        Item->SetNumberField(TEXT("maxSpeed"),It->GetCharacterMovement()->GetMaxSpeed());
        Item->SetBoolField(TEXT("sprinting"),It->bSprinting);
        Item->SetNumberField(TEXT("aimAlpha"),It->Weapon->AimAlpha);
        Item->SetNumberField(TEXT("fov"),It->Camera->FieldOfView);
        Item->SetStringField(TEXT("camera"),It->Camera->GetComponentLocation().ToString());
        Item->SetNumberField(TEXT("damageFlash"),It->DamageFlash);
        Item->SetNumberField(TEXT("hitRegion"),int(It->Reaction.Region));
        Item->SetNumberField(TEXT("hitSequence"),It->Reaction.Sequence);
        Item->SetNumberField(TEXT("legScale"),It->LegSpeedScale());
        Item->SetBoolField(TEXT("attacking"),It->AttackState.Playing);
        Item->SetNumberField(TEXT("attackSequence"),It->AttackState.Sequence);
        Item->SetNumberField(TEXT("attackElapsed"),It->ServerTime()-It->AttackState.Start);
        Item->SetNumberField(TEXT("attackWindup"),It->AttackState.Windup);
        Item->SetNumberField(TEXT("attackVariant"),It->AttackState.Variant);
        Item->SetBoolField(TEXT("crouched"),It->bIsCrouched);
        Item->SetBoolField(TEXT("falling"),It->GetCharacterMovement()->IsFalling());
        if (auto AI = Cast<APersonaAIController>(It->GetController()))
        {
            Item->SetStringField(TEXT("target"),GetNameSafe(AI->Target));
            Item->SetBoolField(TEXT("targetVisible"),AI->bTargetVisible);
            Item->SetNumberField(TEXT("tactic"),int(AI->Tactic));
            Item->SetStringField(TEXT("tacticalGoal"),AI->TacticalGoal.ToString());
            Item->SetStringField(TEXT("lastKnown"),AI->InvestigateLocation.ToString());
            Item->SetBoolField(TEXT("investigating"),AI->bInvestigating);
            Item->SetStringField(TEXT("lastSense"),AI->LastSense.ToString());
            Item->SetBoolField(TEXT("brainRunning"),AI->GetBrainComponent() && AI->GetBrainComponent()->IsRunning());
            Item->SetNumberField(TEXT("pathStatus"),int(AI->GetMoveStatus()));
            Item->SetNumberField(TEXT("pathRevision"),AI->PathRevision);
            Item->SetStringField(TEXT("repathReason"),AI->RepathReason);
            if(auto Path=AI->GetPathFollowingComponent()->GetPath(); Path.IsValid()) { Item->SetBoolField(TEXT("partialPath"),Path->IsPartial()); Item->SetStringField(TEXT("pathEnd"),Path->GetEndLocation().ToString()); }
        }
        Item->SetStringField(TEXT("position"),It->GetActorLocation().ToString());
        Item->SetStringField(TEXT("view"),It->GetBaseAimRotation().ToString());
        Item->SetStringField(TEXT("head"),It->GetMesh()->GetBoneLocation(TEXT("head")).ToString());
        Item->SetStringField(TEXT("footL"),It->GetMesh()->GetBoneLocation(TEXT("foot_l")).ToString());
        Item->SetStringField(TEXT("armL"),It->GetMesh()->GetBoneLocation(TEXT("upperarm_l")).ToString());
        Item->SetStringField(TEXT("handR"),It->GetMesh()->GetSocketLocation(TEXT("hand_r")).ToString());Item->SetStringField(TEXT("armR"),It->GetMesh()->GetBoneLocation(TEXT("upperarm_r")).ToString());
        if (It->Vehicle)
        {
            const FTransform SeatFrame = It->Vehicle->GetActorTransform();
            for (const FName Joint : {FName(TEXT("lowerarm_l")), FName(TEXT("lowerarm_r")), FName(TEXT("hand_l")), FName(TEXT("hand_r"))})
                Item->SetStringField(Joint.ToString(), SeatFrame.InverseTransformPosition(It->GetMesh()->GetBoneLocation(Joint)).ToString());
        }
        Item->SetStringField(TEXT("legL"),It->GetMesh()->GetBoneLocation(TEXT("thigh_l")).ToString());
        Item->SetStringField(TEXT("legR"),It->GetMesh()->GetBoneLocation(TEXT("thigh_r")).ToString());
        Item->SetStringField(TEXT("mesh"),GetNameSafe(It->GetMesh()->GetSkeletalMeshAsset()));
        Item->SetStringField(TEXT("animation"),GetNameSafe(It->GetMesh()->GetAnimInstance()));
        Item->SetStringField(TEXT("held"),GetNameSafe(It->Interaction->Held));
        FTransform Placement; bool PlacementValid=false;
        Item->SetBoolField(TEXT("burnerTarget"),It->Interaction->FindCookwarePlacement(Placement,PlacementValid));
        Item->SetBoolField(TEXT("placementValid"),PlacementValid);
        Item->SetStringField(TEXT("placementPosition"),Placement.GetLocation().ToString());
        auto Preview=It->Interaction->PlacementPreview;
        Item->SetBoolField(TEXT("placementPreview"),Preview && Preview->IsVisible());
        Item->SetNumberField(TEXT("selectedSlot"),It->Interaction->SelectedSlot);
        TArray<TSharedPtr<FJsonValue>> Slots;
        for (auto Prop : It->Interaction->Slots)
        {
            auto Slot=MakeShared<FJsonObject>();
            Slot->SetStringField(TEXT("actor"),GetNameSafe(Prop));
            Slot->SetStringField(TEXT("definition"),Prop ? GetNameSafe(Prop->Definition) : TEXT("None"));
            Slot->SetNumberField(TEXT("quantity"),Prop ? Prop->Quantity : 0);
            Slots.Add(MakeShared<FJsonValueObject>(Slot));
        }
        Item->SetArrayField(TEXT("slots"),Slots);
        if (It->IsLocallyControlled())
        {
            const FTransform CameraTransform=It->Camera->GetComponentTransform();
            Item->SetStringField(TEXT("handInView"),CameraTransform.InverseTransformPosition(It->FirstPersonArms->GetBoneLocation(TEXT("hand_r"))).ToString());
            if (auto Held = It->Interaction->Held)
            {
                const FTransform Actual = Held->OwnerViewMesh->GetComponentTransform().GetRelativeTransform(CameraTransform);
                const FTransform Expected = Held->CarryLocal();
                Item->SetNumberField(TEXT("heldViewPositionError"),FVector::Distance(Actual.GetLocation(),Expected.GetLocation()));
                Item->SetNumberField(TEXT("heldViewRotationError"),FMath::RadiansToDegrees(Actual.GetRotation().AngularDistance(Expected.GetRotation())));
                Item->SetBoolField(TEXT("heldAttachedToCamera"),Held->OwnerViewMesh->GetAttachParent()==It->Camera);
            }
            Item->SetStringField(TEXT("armsAnim"),GetNameSafe(It->FirstPersonArms->GetAnimInstance()));
            Item->SetBoolField(TEXT("armsVisible"),It->FirstPersonArms->IsVisible());
            Item->SetBoolField(TEXT("armsRendered"),It->FirstPersonArms->WasRecentlyRendered(.5f));
            Item->SetStringField(TEXT("armsBounds"),It->FirstPersonArms->Bounds.ToString());
            Item->SetStringField(TEXT("armsTransform"),It->FirstPersonArms->GetRelativeTransform().ToString());
        }
        Players.Add(MakeShared<FJsonValueObject>(Item));
    }
    for (TActorIterator<APersonaProp> It(World); It; ++It)
    {
        auto Item=MakeShared<FJsonObject>();
        auto Holder=It->Holder ? It->Holder->GetPlayerState() : nullptr;
        Item->SetStringField(TEXT("actor"),It->GetName());
        Item->SetNumberField(TEXT("holder"),Holder ? Holder->GetPlayerId() : -1);
        Item->SetStringField(TEXT("position"),It->GetActorLocation().ToString());
        Item->SetStringField(TEXT("definition"),GetNameSafe(It->Definition));
        Item->SetNumberField(TEXT("quantity"),It->Quantity);
        Item->SetStringField(TEXT("itemId"),It->PersistentItemId); Item->SetNumberField(TEXT("tube"),It->WeaponState.Tube);
        Item->SetStringField(TEXT("containerState"),UPersonaLoot::Capture(*It).ContainerState);
        Item->SetNumberField(TEXT("chamber"),int(It->WeaponState.Chamber)); Item->SetBoolField(TEXT("safety"),It->WeaponState.Safety);
        Item->SetNumberField(TEXT("maxStack"),It->StackLimit());
        Item->SetBoolField(TEXT("stowed"),It->bStowed);
        Item->SetStringField(TEXT("mesh"),GetNameSafe(It->Mesh->GetStaticMesh()));
        Item->SetNumberField(TEXT("physicsSpeed"),It->Mesh->GetPhysicsLinearVelocity().Size());
        Item->SetNumberField(TEXT("sweepCorrections"),It->PhysicsSweepCorrections);
        Item->SetBoolField(TEXT("ccd"),It->Mesh->BodyInstance.bUseCCD);
        Item->SetStringField(TEXT("velocity"),It->Mesh->GetPhysicsLinearVelocity().ToString());
        Props.Add(MakeShared<FJsonValueObject>(Item));
    }
    for (TActorIterator<APersonaDoor> It(World); It; ++It)
    {
        auto Item=MakeShared<FJsonObject>();
        Item->SetStringField(TEXT("actor"),It->GetName());
        Item->SetBoolField(TEXT("open"),It->bOpen);
        Item->SetStringField(TEXT("position"),It->GetActorLocation().ToString());
        Doors.Add(MakeShared<FJsonValueObject>(Item));
    }
    int32 ClimbLinks=0; TArray<TSharedPtr<FJsonValue>> Transitions;
    for(TActorIterator<APersonaClimbLink> It(World);It;++It)
    {
        ++ClimbLinks; auto Link=MakeShared<FJsonObject>();
        Link->SetStringField(TEXT("from"),It->Low.ToString()); Link->SetStringField(TEXT("to"),It->High.ToString());
        Link->SetBoolField(TEXT("available"),It->IsSmartLinkEnabled()); Link->SetStringField(TEXT("user"),GetNameSafe(It->User.Get()));
        Transitions.Add(MakeShared<FJsonValueObject>(Link));
    }
    Root->SetArrayField(TEXT("climbTransitions"),Transitions);
    Root->SetNumberField(TEXT("climbLinks"),ClimbLinks);
    Root->SetArrayField(TEXT("characters"),Players);
    Root->SetArrayField(TEXT("props"),Props);
    Root->SetArrayField(TEXT("doors"),Doors);
    TArray<TSharedPtr<FJsonValue>> Hub;
    for(TActorIterator<APersonaHubObject> It(World);It;++It)
    {
        auto H=MakeShared<FJsonObject>(); H->SetStringField(TEXT("actor"),It->GetName()); H->SetStringField(TEXT("id"),It->PersistentId);
        H->SetNumberField(TEXT("kind"),It->Definition ? int(It->Definition->Kind) : -1); H->SetStringField(TEXT("position"),It->GetActorLocation().ToString());
        auto Bounds=It->GetComponentsBoundingBox(true); H->SetStringField(TEXT("boundsMin"),Bounds.Min.ToString()); H->SetStringField(TEXT("boundsMax"),Bounds.Max.ToString());
        H->SetBoolField(TEXT("open"),It->bOpen); H->SetBoolField(TEXT("powered"),It->bPowered);
        H->SetBoolField(TEXT("sharedInventory"),It->Loot->HasSharedInventory());
        TArray<TSharedPtr<FJsonValue>> Parts;
        TArray<UStaticMeshComponent*> Meshes; It->GetComponents(Meshes);
        for(auto Mesh:Meshes) if(Mesh->GetName().StartsWith(TEXT("MovingPart")))
        {
            auto Part=MakeShared<FJsonObject>(); Part->SetStringField(TEXT("mesh"),GetNameSafe(Mesh->GetStaticMesh()));
            Part->SetStringField(TEXT("center"),Mesh->Bounds.Origin.ToString());
            Part->SetStringField(TEXT("location"),Mesh->GetRelativeLocation().ToString());
            Part->SetStringField(TEXT("rotation"),Mesh->GetRelativeRotation().ToString()); Parts.Add(MakeShared<FJsonValueObject>(Part));
        }
        H->SetArrayField(TEXT("parts"),Parts);
        TArray<TSharedPtr<FJsonValue>> Loot;
        for(const auto& R:It->Loot->AllItems()) { auto I=MakeShared<FJsonObject>(); I->SetStringField(TEXT("id"),R.Id); I->SetStringField(TEXT("definition"),R.Definition); I->SetNumberField(TEXT("quantity"),R.Quantity); Loot.Add(MakeShared<FJsonValueObject>(I)); }
        TArray<TSharedPtr<FJsonValue>> Compartments;
        for(const auto& Entry:It->Loot->Compartments)
        {
            auto Part=MakeShared<FJsonObject>(); Part->SetStringField(TEXT("id"),Entry.Id.ToString()); Part->SetStringField(TEXT("label"),Entry.Label); Part->SetBoolField(TEXT("open"),Entry.Open);
            TArray<TSharedPtr<FJsonValue>> Records;
            for(const auto& R:*It->Loot->Contents(Entry.Id)) { auto I=MakeShared<FJsonObject>(); I->SetStringField(TEXT("id"),R.Id); I->SetStringField(TEXT("definition"),R.Definition); I->SetNumberField(TEXT("quantity"),R.Quantity); Records.Add(MakeShared<FJsonValueObject>(I)); }
            Part->SetArrayField(TEXT("items"),Records); Compartments.Add(MakeShared<FJsonValueObject>(Part));
        }
        H->SetArrayField(TEXT("compartments"),Compartments);
        H->SetArrayField(TEXT("items"),Loot); Hub.Add(MakeShared<FJsonValueObject>(H));
    }
    Root->SetArrayField(TEXT("hub"),Hub);
    FString Text;
    FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Text));
    const FString Target=Directory/(Role+TEXT(".json"));
    FFileHelper::SaveStringToFile(Text,*(Target+TEXT(".tmp")));
    IFileManager::Get().Move(*Target,*(Target+TEXT(".tmp")),true,true);
}
