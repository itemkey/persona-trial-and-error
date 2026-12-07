#include "PersonaHeists.h"
#include "PersonaHeistVehicle.h"
#include "PersonaHub.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaWeapon.h"
#include "PersonaLoot.h"
#include "PersonaSave.h"
#include "PersonaAI.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

APersonaHeistPoint::APersonaHeistPoint()
{
    bReplicates=true;PrimaryActorTick.bCanEverTick=true;Mesh=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));SetRootComponent(Mesh);Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Lid=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));Lid->SetupAttachment(Mesh);Lid->SetCollisionProfileName(TEXT("BlockAll"));
    Label=CreateDefaultSubobject<UTextRenderComponent>(TEXT("Number"));Label->SetupAttachment(Mesh);Label->SetText(FText::GetEmpty());Label->SetHorizontalAlignment(EHTA_Center);Label->SetWorldSize(16);Label->SetTextRenderColor(FColor(220,220,220));
}
void APersonaHeistPoint::BeginPlay(){Super::BeginPlay();Initial=GetActorTransform();if(PointRole==TEXT("TrainBox")){Label->SetText(FText::FromString(FString::Printf(TEXT("%03d"),Index+1)));Label->SetRelativeLocationAndRotation(FVector(0,TrainLocal.Y>0?-37:37,40),FRotator(0,TrainLocal.Y>0?-90:90,0));}}
void APersonaHeistPoint::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaHeistPoint,Open);}
FText APersonaHeistPoint::InteractionLabel_Implementation() const
{return FText::FromString(PointRole==TEXT("TrainBox")?FString::Printf(TEXT("E — ящик %03d"),Index+1):PointRole==TEXT("VaultControl")?TEXT("E — хранилище / установить динамит"):PointRole==TEXT("ReconCamera")?TEXT("E — изучить камеру"):PointRole==TEXT("ReconAlarm")?TEXT("E — изучить порядок тревоги"):PointRole==TEXT("ReconCashier")?TEXT("E — узнать о сотрудниках"):TEXT(""));}
void APersonaHeistPoint::Interact_Implementation(APersonaCharacter* C){if(HasAuthority())if(auto H=APersonaHeistDirector::Get(GetWorld()))H->Interact(C,this);}
void APersonaHeistPoint::Tick(float Delta)
{
    Super::Tick(Delta);auto H=APersonaHeistDirector::Get(GetWorld());if(!H)return;
    if(PointRole==TEXT("VaultDoor")){Mesh->SetVisibility(!H->Breached);Mesh->SetCollisionEnabled(H->Breached?ECollisionEnabled::NoCollision:ECollisionEnabled::QueryAndPhysics);SetActorRotation(Initial.Rotator()+FRotator(0,H->Vault?95:0,0));}
    if(PointRole==TEXT("VaultDebris")){Mesh->SetVisibility(H->Breached);Mesh->SetCollisionEnabled(H->Breached?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);}
    if(PointRole==TEXT("Cordon")){Mesh->SetVisibility(H->Cordon);Mesh->SetCollisionEnabled(H->Cordon?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);}
    if(PointRole==TEXT("TrainRoot")){FVector P=Initial.GetLocation();P.X=H->TrainX;SetActorLocation(P);}
    if(PointRole==TEXT("TrainBox"))
    {
        for(TActorIterator<APersonaHeistPoint> I(GetWorld());I;++I)if(I->PointRole==TEXT("TrainRoot")){SetActorLocation(I->GetActorLocation()+TrainLocal);break;}
        Lid->SetRelativeRotation(FRotator(Open?-105:0,0,0));
    }
}
APersonaHeistDirector::APersonaHeistDirector(){bReplicates=true;bAlwaysRelevant=true;PrimaryActorTick.bCanEverTick=true;SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));SetNetUpdateFrequency(10);}
APersonaHeistDirector* APersonaHeistDirector::Get(UWorld* W){for(TActorIterator<APersonaHeistDirector>I(W);I;++I)return *I;return nullptr;}
void APersonaHeistDirector::BeginPlay(){Super::BeginPlay();if(HasAuthority())Restore();}
void APersonaHeistDirector::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaHeistDirector,Recon);DOREPLIFETIME(APersonaHeistDirector,Vault);DOREPLIFETIME(APersonaHeistDirector,Breached);DOREPLIFETIME(APersonaHeistDirector,Cordon);DOREPLIFETIME(APersonaHeistDirector,Police);DOREPLIFETIME(APersonaHeistDirector,TrainX);DOREPLIFETIME(APersonaHeistDirector,Status);}
TArray<APersonaHeistPoint*> APersonaHeistDirector::Points(FName PointRole) const
{
    TArray<APersonaHeistPoint*> Result;auto D=APersonaTrialDirector::Get(GetWorld());if(!D)return Result;
    for(TActorIterator<APersonaHeistPoint>I(GetWorld());I;++I)if(I->PointRole==PointRole && I->Scenario==D->Run.TrialId)Result.Add(*I);
    Result.Sort([](const auto&A,const auto&B){return A.Index<B.Index;});return Result;
}
void APersonaHeistDirector::Capture()
{
    if(!HasAuthority())return;auto S=GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();if(!S->Active)return;
    State.Recon=Recon;State.TrainPosition=TrainX;S->Active->Heist=State;S->Active->Vehicles.Reset();
    for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I){FPersonaVehicleRecord R;I->Capture(R);S->Active->Vehicles.Add(R);}
}
void APersonaHeistDirector::Restore()
{
    auto S=GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();if(!S->Active)return;State=S->Active->Heist;TrainX=State.TrainPosition;Recon=State.Recon;Vault=State.Vault;Breached=State.Breached;Cordon=State.Cordon;Police=State.Police;
}
void APersonaHeistDirector::Start()
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !D || !IsHeist(D->Run.TrialId))return;
    if(State.RunId!=D->Run.Id){const uint8 Learned=Recon;State=FPersonaHeistRecord();State.Recon=Learned;State.RunId=D->Run.Id;Vault=Breached=Cordon=Police=false;TrainX=-65000;}
    if(State.Initialized)return;State.Initialized=true;
    // Run.Seed is public. The secret crate must use independent server RNG,
    // then be stored once rather than reconstructed from that public seed.
    State.WinningBox=D->Run.TrialId==TEXT("TrainHeist")?FMath::RandRange(0,49):-1;
    APersonaHeistVehicle* Car=nullptr;for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->TrialRun==D->Run.Id){Car=*I;break;}
    if(!Car){const auto P=Points(TEXT("Car"));if(!P.IsEmpty()){Car=GetWorld()->SpawnActor<APersonaHeistVehicle>(P[0]->GetActorLocation(),FRotator(0,-90,0));if(Car){Car->TrialRun=D->Run.Id;Car->Locked=D->Run.TrialId==TEXT("TrainHeist");}}}
    if(Car)State.CarId=Car->VehicleId;SpawnNPCs();Capture();
}
void APersonaHeistDirector::SpawnNPCs()
{
    auto D=APersonaTrialDirector::Get(GetWorld());auto GM=GetWorld()->GetAuthGameMode<APersonaGameMode>();if(!D || !GM || !GM->NPCClass)return;
    auto Spawn=[&](APersonaHeistPoint* P,const FString& PointRole,bool Armed)
    {
        FString Id=D->Run.Id+TEXT("_heist_")+PointRole+FString::FromInt(P->Index);if(State.NPCs.Contains(Id))return;
        FActorSpawnParameters Params;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        auto C=GetWorld()->SpawnActor<APersonaCharacter>(GM->NPCClass,P->GetActorLocation(),FRotator::ZeroRotator,Params);if(!C)return;C->PersistentId=Id;C->Tags.Add(Armed?TEXT("HeistGuard"):TEXT("HeistEmployee"));C->Tags.Add(TEXT("HeistPassive"));State.NPCs.Add(Id);
        if(PointRole==TEXT("Driver"))State.DriverId=Id;
        if(Armed){C->Tags.Add(TEXT("ConstructionGuard"));C->DamageScale=.22f;FPersonaInventoryRecord Gun;Gun.TrialRun=D->Run.Id;Gun.Definition=TEXT("/Game/Persona/Items/DA_Shotgun.DA_Shotgun");Gun.Weapon.Tube=6;Gun.Weapon.Chamber=EPersonaChamber::Live;if(auto G=UPersonaLoot::Spawn(GetWorld(),Gun,C->GetActorTransform()))C->Interaction->Store(G);FPersonaInventoryRecord Ammo;Ammo.TrialRun=D->Run.Id;Ammo.Definition=TEXT("/Game/Persona/Items/DA_Ammo12GA.DA_Ammo12GA");Ammo.Quantity=18;if(auto A=UPersonaLoot::Spawn(GetWorld(),Ammo,C->GetActorTransform()))C->Interaction->Store(A);}
    };
    if(D->Run.TrialId==TEXT("Bank"))
    {
        for(auto P:Points(TEXT("Employee")))Spawn(P,TEXT("Employee"),false);
        const auto Guards=Points(TEXT("Guard"));const int32 N=FMath::Min(Guards.Num(),2+D->Run.DifficultyPlayers);for(int32 I=0;I<N;++I)Spawn(Guards[I],TEXT("Guard"),true);
    }
    else if(State.TrainStopped)
    {
        for(auto P:Points(TEXT("Machinist")))Spawn(P,TEXT("Driver"),true);
        if(auto Root=Points(TEXT("TrainRoot"));!Root.IsEmpty())
            for(int32 I=0;I<1+D->Run.DifficultyPlayers;++I)
            {
                const FString Id=D->Run.Id+TEXT("_heist_RailGuard")+FString::FromInt(I);if(State.NPCs.Contains(Id))continue;
                auto C=GetWorld()->SpawnActor<APersonaCharacter>(GM->NPCClass,Root[0]->GetActorLocation()+FVector(-1000-I*900, -250,100),FRotator::ZeroRotator);if(!C)continue;C->PersistentId=Id;C->Tags.Add(TEXT("HeistGuard"));C->Tags.Add(TEXT("ConstructionGuard"));C->DamageScale=.22f;State.NPCs.Add(Id);
                FPersonaInventoryRecord G;G.TrialRun=D->Run.Id;G.Definition=TEXT("/Game/Persona/Items/DA_Shotgun.DA_Shotgun");G.Weapon.Tube=6;G.Weapon.Chamber=EPersonaChamber::Live;if(auto Gun=UPersonaLoot::Spawn(GetWorld(),G,C->GetActorTransform()))C->Interaction->Store(Gun);
            }
    }
}
void APersonaHeistDirector::Alarm(APersonaCharacter* C)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !D || !C || C->bNPC || !D->InRun(C) || D->Run.Lift!=EPersonaLiftPhase::Arena || D->Run.TrialId!=TEXT("Bank"))return;
    if(!State.Alarm){State.Alarm=true;State.CallAt=State.Elapsed+((Recon&2)?D->Definition->ScoutCallDelay:D->Definition->AlarmDelay);State.PoliceAt=State.CallAt+D->Definition->PoliceDelay;}
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(State.NPCs.Contains(I->PersistentId) && I->ActorHasTag(TEXT("HeistGuard")))I->Tags.Remove(TEXT("HeistPassive"));
}
void APersonaHeistDirector::Employee(APersonaCharacter* C,APersonaCharacter* Staff)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D || D->Run.TrialId!=TEXT("Bank") || !C || !Staff || !C->IsAlive() || !Staff->IsAlive() || !State.NPCs.Contains(Staff->PersistentId) || !D->InRun(C))return;
    Staff->SetActorRotation((C->GetActorLocation()-Staff->GetActorLocation()).Rotation());
    const bool Armed=C->Interaction->Held && C->Interaction->Held->Definition && C->Interaction->Held->Definition->bShotgun;
    if(!Armed){if(State.Alarm){C->Interaction->ClientFeedback(TEXT("После нападения мирная разведка недоступна"));return;}Recon|=4;C->Interaction->ClientFeedback(TEXT("Сотрудник второй кассы боится угроз. Сведения сохранены для хаба."));Capture();return;}
    Alarm(C);if(State.Vault)return;State.Coercer=C->PersistentId;State.Employee=Staff->PersistentId.EndsWith(TEXT("1"))?1:0;LastCoercion=GetWorld()->GetTimeSeconds();C->Interaction->ClientFeedback(TEXT("Держите сотрудника под прицелом, пока он открывает хранилище"));
}
void APersonaHeistDirector::Interact(APersonaCharacter* C,APersonaHeistPoint* P)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !C || !P || !C->IsAlive() || C->bTransit || !D || D->Run.Lift!=EPersonaLiftPhase::Arena || !D->InRun(C) || P->Scenario!=D->Run.TrialId || !C->Interaction->CanReachLoot(P))return;
    bool Armed=false;for(auto Item:C->Interaction->Slots)if(Item && Item->Definition && Item->Definition->bShotgun)Armed=true;
    if(P->PointRole.ToString().StartsWith(TEXT("Recon")))
    {
        if(Armed || State.Alarm){C->Interaction->ClientFeedback(TEXT("Мирная разведка доступна без оружия до нападения"));return;}
        Recon|=P->PointRole==TEXT("ReconCamera")?1:P->PointRole==TEXT("ReconAlarm")?2:4;C->Interaction->ClientFeedback(TEXT("Сведения сохранены для всех участников хаба"));Capture();return;
    }
    if(P->PointRole==TEXT("VaultControl") && !State.Vault && State.BlastAt==0)
    {
        auto Item=C->Interaction->Held;
        if(!Item || !Item->Definition || !Item->Definition->bDynamite){C->Interaction->ClientFeedback(TEXT("Нужен динамит в руках либо сотрудник под угрозой"));return;}
        if(Item->TrialRun.Len()){C->Interaction->ClientFeedback(TEXT("Сначала вывезите динамит в хаб"));return;}
        if(--Item->Quantity<=0){C->Interaction->Remove(Item);Item->Destroy();}else Item->ForceNetUpdate();Alarm(C);State.BlastAt=State.Elapsed+8;C->Interaction->ClientFeedback(TEXT("Заряд установлен. Отойдите от хранилища!"));Capture();return;
    }
    if(P->PointRole==TEXT("TrainBox") && State.TrainStopped && !State.TrainMissed)
    {
        if(State.OpenedBoxes.Contains(P->Index))return;State.OpenedBoxes.Add(P->Index);P->Open=true;
        if(P->Index==State.WinningBox)GrantDynamite();else C->Interaction->ClientFeedback(TEXT("Здесь нет динамита"));Capture();
    }
}
void APersonaHeistDirector::GrantCash()
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(State.CashSpawned || !D)return;State.CashSpawned=true;
    for(auto P:Points(TEXT("Cash")))
    {FPersonaInventoryRecord R;R.Id=D->Run.Id+TEXT("_cash_")+FString::FromInt(P->Index);R.TrialRun=D->Run.Id;R.Definition=TEXT("/Game/Persona/Progression/DA_Banknote.DA_Banknote");R.Quantity=100;UPersonaLoot::Spawn(GetWorld(),R,P->GetActorTransform());}
}
void APersonaHeistDirector::GrantDynamite()
{
    if(State.DynamiteSpawned)return;auto D=APersonaTrialDirector::Get(GetWorld());if(!D)return;
    bool DriverDead=false;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->PersistentId==State.DriverId)DriverDead=!I->IsAlive();
    if(!DriverDead)return;
    for(auto P:Points(TEXT("TrainBox")))if(P->Index==State.WinningBox)
    {FPersonaInventoryRecord R;R.Id=D->Run.Id+TEXT("_dynamite");R.TrialRun=D->Run.Id;R.Definition=TEXT("/Game/Persona/Heists/DA_Dynamite.DA_Dynamite");R.Quantity=1;auto T=P->GetActorTransform();T.AddToTranslation(FVector(0,0,15));if(UPersonaLoot::Spawn(GetWorld(),R,T))State.DynamiteSpawned=true;break;}
}
void APersonaHeistDirector::SpawnPolice()
{
    if(State.Police)return;State.Police=true;Police=true;auto D=APersonaTrialDirector::Get(GetWorld());auto GM=GetWorld()->GetAuthGameMode<APersonaGameMode>();auto Entries=Points(TEXT("Police"));if(!D || !GM || Entries.IsEmpty())return;
    const int32 N=4+2*D->Run.DifficultyPlayers;
    for(int32 I=0;I<N;++I)
    {
        const FString Id=D->Run.Id+TEXT("_heist_Police")+FString::FromInt(I);if(State.NPCs.Contains(Id))continue;
        auto C=GetWorld()->SpawnActor<APersonaCharacter>(GM->NPCClass,Entries[I%Entries.Num()]->GetActorLocation()+FVector((I/Entries.Num())*100,0,0),FRotator::ZeroRotator);if(!C)continue;
        C->PersistentId=Id;C->Tags.Add(TEXT("HeistGuard"));C->Tags.Add(TEXT("ConstructionGuard"));C->DamageScale=.28f;State.NPCs.Add(Id);FPersonaInventoryRecord R;R.TrialRun=D->Run.Id;R.Definition=TEXT("/Game/Persona/Items/DA_Shotgun.DA_Shotgun");R.Weapon.Tube=6;R.Weapon.Chamber=EPersonaChamber::Live;if(auto Gun=UPersonaLoot::Spawn(GetWorld(),R,C->GetActorTransform()))C->Interaction->Store(Gun);
    }
}
void APersonaHeistDirector::UpdateBank(float Delta)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D)return;
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && D->InRun(*I) && I->IsAlive())
    {
        const FVector P=I->GetActorLocation()-D->LiftBottom;
        // A visible firearm or entry behind the counters ends the peaceful visit.
        if(P.X>12700 && P.X<15700 && P.Y< -11700 && P.Y> -14300)
        {bool Armed=false;for(auto Item:I->Interaction->Slots)if(Item && Item->Definition && Item->Definition->bShotgun)Armed=true;if(Armed || P.X>14150)Alarm(*I);}
    }
    if(State.Alarm && State.Elapsed>=State.CallAt && State.Elapsed>=State.PoliceAt){Cordon=State.Cordon=true;SpawnPolice();}
    if(State.BlastAt>0 && State.Elapsed>=State.BlastAt && !State.Breached){State.Vault=State.Breached=Vault=Breached=true;GrantCash();}
    if(!State.Coercer.IsEmpty() && !State.Vault)
    {
        APersonaCharacter* C=nullptr;APersonaCharacter* Staff=nullptr;
        for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I){if(I->PersistentId==State.Coercer)C=*I;if(I->PersistentId.EndsWith(TEXT("Employee")+FString::FromInt(State.Employee)) && State.NPCs.Contains(I->PersistentId))Staff=*I;}
        if(C && Staff && C->IsAlive() && !C->bOffline && !C->Vehicle && C->Controller && C->Controller->LineOfSightTo(Staff) && Staff->IsAlive() && C->Interaction->Held && C->Interaction->Held->Definition && C->Interaction->Held->Definition->bShotgun && FVector::DistSquared(C->GetActorLocation(),Staff->GetActorLocation())<FMath::Square(1200.f))
        {
            const FVector To=(Staff->GetActorLocation()-C->GetPawnViewLocation()).GetSafeNormal();if(FVector::DotProduct(To,C->GetBaseAimRotation().Vector())>.9f){State.Coercion+=Delta;if(State.Coercion>=((Recon&4) && State.Employee==1?15:40)){State.Vault=Vault=true;GrantCash();}}
        }
    }
    Status=State.Cordon?TEXT("БАНК · ОЦЕПЛЕНИЕ\nПуть отрезан. Вывоз недоступен.\nВернуться без добычи: Tab → голосование за выход без добычи."):!State.Alarm?FString::Printf(TEXT("БАНК · Мирное посещение\nРазведка: камеры %s · тревога %s · кассир %s\nДля разведки уберите оружие в багажник."),(Recon&1)?TEXT("✓"):TEXT("—"),(Recon&2)?TEXT("✓"):TEXT("—"),(Recon&4)?TEXT("✓"):TEXT("—")):State.Elapsed<State.CallAt?FString::Printf(TEXT("БАНК · ТРЕВОГА\nДо вызова полиции: %.0f с"),FMath::Max(0.f,State.CallAt-State.Elapsed)):FString::Printf(TEXT("БАНК · До оцепления: %.0f с\nХранилище: %s\nВывезите деньги на лифте."),FMath::Max(0.f,State.PoliceAt-State.Elapsed),State.Vault?TEXT("открыто"):*FString::Printf(TEXT("давление %.0f%%"),State.Coercion/((Recon&4)&&State.Employee==1?15:40)*100));
}
void APersonaHeistDirector::UpdateTrain(float Delta)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D)return;const float Deadline=D->Definition->TrainArrival;
    auto Car=APersonaHeistVehicle::Find(GetWorld(),State.CarId);auto Cross=Points(TEXT("Crossing"));
    if(!State.TrainStopped && !State.TrainStopping && !State.TrainMissed)
    {
        TrainX=FMath::Lerp(-65000.f,35350.f,State.Elapsed/Deadline);
        if(Car && Car->Locked && State.Elapsed>D->Definition->HackLimit)State.TrainMissed=true;
        if(State.Elapsed>Deadline)State.TrainMissed=true;
        else if(State.Elapsed>Deadline-12 && Car && !Cross.IsEmpty() && FMath::Abs(Car->GetActorLocation().Y-Cross[0]->GetActorLocation().Y)<200 && FMath::Abs(Car->GetActorLocation().X-Cross[0]->GetActorLocation().X)<700)
        {State.TrainStopping=true;State.StopTime=State.Elapsed;State.StopX=TrainX;}
    }
    if(State.TrainStopping && !State.TrainStopped)
    {
        const float A=FMath::Clamp((State.Elapsed-State.StopTime)/FMath::Max(1.f,Deadline-State.StopTime),0.f,1.f);TrainX=FMath::Lerp(State.StopX,33000.f,FMath::SmoothStep(0.f,1.f,A));
        if(A>=1){State.TrainStopped=true;State.PoliceAt=State.Elapsed+D->Definition->PoliceDelay;SpawnNPCs();for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(State.NPCs.Contains(I->PersistentId))I->Tags.Remove(TEXT("HeistPassive"));}
    }
    if(State.TrainStopped){TrainX=33000;if(State.Elapsed>=State.PoliceAt)SpawnPolice();if(State.OpenedBoxes.Contains(State.WinningBox))GrantDynamite();}
    if(State.TrainMissed)TrainX+=Delta*800;
    Status=State.TrainMissed?TEXT("ПОЕЗД · Не успели\nВернитесь на лифте и попробуйте снова."):State.TrainStopped?FString::Printf(TEXT("ПОЕЗД · %s\nОбыскано ящиков: %d / 50\n%s"),State.Police?TEXT("Полиция прибыла — эвакуация ещё доступна"):*FString::Printf(TEXT("До полиции %.0f с"),FMath::Max(0.f,State.PoliceAt-State.Elapsed)),State.OpenedBoxes.Num(),State.DynamiteSpawned?TEXT("Вывезите динамит в хаб"):TEXT("Нейтрализуйте машиниста и найдите динамит")):FString::Printf(TEXT("ПОЕЗД · До переезда %.0f с\n%s"),FMath::Max(0.f,Deadline-State.Elapsed),Car && Car->Locked?*FString::Printf(TEXT("Взломайте машину: %.0f с"),FMath::Max(0.f,D->Definition->HackLimit-State.Elapsed)):TEXT("Доезжайте до переезда и перекройте путь машиной"));
}
void APersonaHeistDirector::Tick(float Delta)
{
    Super::Tick(Delta);if(!HasAuthority())return;auto D=APersonaTrialDirector::Get(GetWorld());if(!D || !IsHeist(D->Run.TrialId) || D->Run.Phase!=EPersonaTrialPhase::Heist || !D->ArenaReady())return;
    if(!State.Initialized || State.RunId!=D->Run.Id)Start();if(D->Run.Lift!=EPersonaLiftPhase::Arena)return;
    Step+=Delta;if(Step<.1f)return;const float Dt=bAdminFreezeClock?0:Step;Step=0;State.Elapsed+=Dt;
    bool AnyAlive=false;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && D->InRun(*I) && I->IsAlive())AnyAlive=true;
    if(!AnyAlive){D->EndHeist(false);return;}
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(State.NPCs.Contains(I->PersistentId))
    {I->GuardFaction=D->Run.Id;if(I->PersistentId.Contains(TEXT("Employee")))I->Tags.AddUnique(TEXT("HeistEmployee"));else{I->Tags.AddUnique(TEXT("HeistGuard"));I->Tags.AddUnique(TEXT("ConstructionGuard"));if(State.Alarm || D->Run.TrialId==TEXT("TrainHeist"))I->Tags.Remove(TEXT("HeistPassive"));else I->Tags.AddUnique(TEXT("HeistPassive"));}}
    if(D->Run.TrialId==TEXT("Bank"))UpdateBank(Dt);else UpdateTrain(Dt);
    if(!State.AbortVotes.IsEmpty()){int32 Alive=0,Votes=0;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(D->InRun(*I) && I->IsAlive() && !I->bOffline){++Alive;if(State.AbortVotes.Contains(I->PersistentId))++Votes;}Status+=FString::Printf(TEXT("\nВыход без добычи: %d / %d голосов · Tab — меню"),Votes,Alive);if(Alive>0 && Votes==Alive){D->EndHeist(false);return;}}
    for(auto P:Points(TEXT("TrainBox")))P->Open=State.OpenedBoxes.Contains(P->Index);
}
bool APersonaHeistDirector::BeforeLift(APersonaCharacter* C,bool Up)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D || !C)return false;
    if(Up && D->Run.TrialId==TEXT("Bank") && State.Cordon){C->Interaction->ClientFeedback(TEXT("Территория оцеплена. Вывоз невозможен"));return false;}
    const FVector Base=Up?D->LiftBottom:D->LiftTop;int32 OwnedCount=0,NewCars=0;for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->Owned)++OwnedCount;
    for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)
    {
        const FVector P=I->GetActorLocation()-Base;if(FMath::Abs(P.X)>600 || FMath::Abs(P.Y)>600 || FMath::Abs(P.Z)>250)continue;
        const FBox B=I->GetComponentsBoundingBox(true);
        if(B.Max.X<Base.X-280 || B.Min.X>Base.X+280 || B.Max.Y<Base.Y-280 || B.Min.Y>Base.Y+280)continue;
        if(!Up && D->Run.TrialId==TEXT("TrainHeist")){C->Interaction->ClientFeedback(TEXT("Для ограбления поезда оставьте свою машину в хабе"));return false;}
        if(B.Min.X<Base.X-280 || B.Max.X>Base.X+280 || B.Min.Y<Base.Y-280 || B.Max.Y>Base.Y+280){C->Interaction->ClientFeedback(TEXT("Полностью разместите машину на платформе"));return false;}
        if(I->GetVelocity().Size()>20){C->Interaction->ClientFeedback(TEXT("Остановите машину и включите ручник"));return false;}
        if(!I->Handbrake){C->Interaction->ClientFeedback(TEXT("Включите ручник перед поездкой на лифте"));return false;}
        if(Up && !I->Owned && OwnedCount+NewCars>=4){C->Interaction->ClientFeedback(TEXT("В хабе уже четыре машины. Вывезите пассажиров и груз отдельно"));return false;}
        if(Up && !I->Owned)++NewCars;
    }
    return true;
}
void APersonaHeistDirector::LiftStart(bool Up,const FTransform& Platform)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D)return;
    for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I){const FVector P=I->GetActorLocation()-Platform.GetLocation();if(FMath::Abs(P.X)<280 && FMath::Abs(P.Y)<280 && FMath::Abs(P.Z)<200){I->Doors=0;I->TrunkOpen=false;I->SetLift(true,Platform);if(!Up)I->TrialRun=D->Run.Id;}}
}
void APersonaHeistDirector::LiftTick(const FTransform& Platform)
{for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->LiftMounted)I->SetActorTransform(I->LiftRelative*Platform,false,nullptr,ETeleportType::TeleportPhysics);}
void APersonaHeistDirector::LiftFinish(bool Up)
{
    for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->LiftMounted)
    {I->SetLift(false);if(Up){I->Owned=true;I->TrialRun.Reset();for(auto& R:I->Loot->Items)R.TrialRun.Reset();}}
}
void APersonaHeistDirector::Finish(bool Success)
{
    const FString Run=State.RunId;TArray<AActor*> Remove;
    for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->TrialRun==Run && !Run.IsEmpty()){for(auto C:I->Seats)if(C)I->Exit(C,true);Remove.Add(*I);}
    for(auto Actor:Remove)Actor->Destroy();State.Initialized=false;State.RunId.Reset();Status.Reset();Cordon=Police=Vault=Breached=false;
}
void APersonaHeistDirector::Abort(APersonaCharacter* C)
{auto D=APersonaTrialDirector::Get(GetWorld());if(HasAuthority() && D && C && C->IsAlive() && D->InRun(C) && D->Run.Phase==EPersonaTrialPhase::Heist && D->Run.Lift==EPersonaLiftPhase::Arena && IsHeist(D->Run.TrialId)){State.AbortVotes.AddUnique(C->PersistentId);C->Interaction->ClientFeedback(TEXT("Голос за общий выход без добычи принят"));}}
void APersonaHeistDirector::FreezeRestoredVehicles(bool Frozen)
{for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(Frozen)I->GetMesh()->SetSimulatePhysics(false);}
