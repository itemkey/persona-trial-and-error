#include "PersonaHeistVehicle.h"
#include "PersonaFramework.h"
#include "PersonaHeists.h"
#include "PersonaCharacter.h"
#include "PersonaHub.h"
#include "PersonaLoot.h"
#include "PersonaWeapon.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "PersonaSave.h"
#include "GameFramework/GameStateBase.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "AIController.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

UPersonaFrontWheel::UPersonaFrontWheel()
{
    WheelRadius=31;WheelWidth=22;MaxSteerAngle=40;bAffectedBySteering=true;bAffectedByEngine=false;bAffectedByBrake=true;FrictionForceMultiplier=2;
    SuspensionMaxRaise=7;SuspensionMaxDrop=8;SpringRate=300;SpringPreload=50;SuspensionDampingRatio=.6f;
}
UPersonaRearWheel::UPersonaRearWheel()
{
    WheelRadius=31;WheelWidth=22;MaxSteerAngle=0;bAffectedBySteering=false;bAffectedByEngine=true;bAffectedByBrake=true;bAffectedByHandbrake=true;FrictionForceMultiplier=2;
    SuspensionMaxRaise=7;SuspensionMaxDrop=8;SpringRate=300;SpringPreload=50;SuspensionDampingRatio=.6f;
}
APersonaHeistVehicle::APersonaHeistVehicle()
{
    bReplicates=true;bAlwaysRelevant=true;SetReplicateMovement(true);SetNetUpdateFrequency(30);PrimaryActorTick.bCanEverTick=true;
    AutoPossessAI=EAutoPossessAI::PlacedInWorldOrSpawned;AIControllerClass=AAIController::StaticClass();
    Loot=CreateDefaultSubobject<UPersonaLoot>(TEXT("Cargo"));Loot->Capacity=24;Seats.SetNum(4);EngineAudio=CreateDefaultSubobject<UAudioComponent>(TEXT("EngineAudio"));EngineAudio->SetupAttachment(GetMesh());EngineAudio->bAutoActivate=false;EngineAudio->bOverrideAttenuation=true;EngineAudio->AttenuationOverrides.bAttenuate=true;EngineAudio->AttenuationOverrides.AttenuationShapeExtents=FVector(250);EngineAudio->AttenuationOverrides.FalloffDistance=1800;
    auto M=CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());M->SetRequiresControllerForInputs(true);
    M->Mass=1100;M->SleepThreshold=0;M->ChassisWidth=175;M->ChassisHeight=85;M->bEnableCenterOfMassOverride=true;M->CenterOfMassOverride=FVector(0,0,45);M->WheelSetups.SetNum(4);
    const FName Names[]={TEXT("Wheel_FL"),TEXT("Wheel_FR"),TEXT("Wheel_RL"),TEXT("Wheel_RR")};
    for(int32 I=0;I<4;++I){M->WheelSetups[I].BoneName=Names[I];M->WheelSetups[I].WheelClass=I<2?UPersonaFrontWheel::StaticClass():UPersonaRearWheel::StaticClass();}
    M->TransmissionSetup.bUseAutomaticGears=false;M->TransmissionSetup.ForwardGearRatios={4.6f,2.55f,1.65f,1.2f,.95f};M->TransmissionSetup.ReverseGearRatios={7.5f};M->TransmissionSetup.FinalRatio=6.5f;
    GetMesh()->SetCollisionProfileName(TEXT("Vehicle"));GetMesh()->SetSimulatePhysics(false);
    static ConstructorHelpers::FObjectFinder<UPersonaVehicleDefinition> CarSource(TEXT("/Game/Persona/Heists/DA_HeistCar.DA_HeistCar"));
    if(CarSource.Succeeded()){Definition=CarSource.Object;GetMesh()->SetSkeletalMeshAsset(Definition->Body);}
}
void APersonaHeistVehicle::Configure()
{
    if(!Definition)Definition=LoadObject<UPersonaVehicleDefinition>(nullptr,TEXT("/Game/Persona/Heists/DA_HeistCar.DA_HeistCar"));
    if(!Definition || !Definition->Body)return;
    GetMesh()->SetSkeletalMeshAsset(Definition->Body);
    for(const auto& Part:Definition->Parts)
    {
        if(Visuals.Contains(Part.Name))continue;
        auto V=NewObject<UStaticMeshComponent>(this,MakeUniqueObjectName(this,UStaticMeshComponent::StaticClass(),Part.Name));V->SetupAttachment(GetMesh());V->SetStaticMesh(Part.Mesh);V->SetRelativeLocation(Part.Offset);
        V->SetCollisionEnabled(ECollisionEnabled::QueryOnly);V->SetCollisionResponseToAllChannels(ECR_Ignore);V->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);V->RegisterComponent();Visuals.Add(Part.Name,V);
    }
    auto M=CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());M->EnableMechanicalSim(false);M->SetUseAutomaticGears(false);M->SetRequiresControllerForInputs(!HasAuthority());
    GetMesh()->SetSimulatePhysics(HasAuthority() && !LiftMounted && !Restoring);
    if(HasAuthority()) {M->RecreatePhysicsState();if(!Controller)SpawnDefaultController();}
}
void APersonaHeistVehicle::BeginPlay()
{
    Super::BeginPlay();EngineAudio->SetSound(LoadObject<USoundBase>(nullptr,TEXT("/Game/Persona/Audio/Motor.Motor")));if(HasAuthority() && VehicleId.IsEmpty())VehicleId=FGuid::NewGuid().ToString(EGuidFormats::Digits);Configure();
    if(HasAuthority() && HackSequence.IsEmpty()){FRandomStream R(GetTypeHash(VehicleId));for(int32 I=0;I<6;++I)HackSequence.Add(R.RandRange(1,3));}
}
void APersonaHeistVehicle::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APersonaHeistVehicle,VehicleId);DOREPLIFETIME(APersonaHeistVehicle,TrialRun);DOREPLIFETIME(APersonaHeistVehicle,Owned);DOREPLIFETIME(APersonaHeistVehicle,Locked);
    DOREPLIFETIME(APersonaHeistVehicle,Engine);DOREPLIFETIME(APersonaHeistVehicle,Handbrake);DOREPLIFETIME(APersonaHeistVehicle,RPM);DOREPLIFETIME(APersonaHeistVehicle,Gear);DOREPLIFETIME(APersonaHeistVehicle,Doors);DOREPLIFETIME(APersonaHeistVehicle,TrunkOpen);DOREPLIFETIME(APersonaHeistVehicle,Seats);
    DOREPLIFETIME(APersonaHeistVehicle,Input);
    DOREPLIFETIME(APersonaHeistVehicle,WheelOffsets);DOREPLIFETIME(APersonaHeistVehicle,LiftMounted);DOREPLIFETIME(APersonaHeistVehicle,LiftRelative);
}
FVector APersonaHeistVehicle::Marker(FName Name) const
{return Definition && Definition->Markers.Contains(Name) ? GetActorTransform().TransformPosition(Definition->Markers[Name]) : GetActorLocation();}
APersonaHeistVehicle* APersonaHeistVehicle::Find(UWorld* W,const FString& Id)
{for(TActorIterator<APersonaHeistVehicle> I(W);I;++I)if(I->VehicleId==Id)return *I;return nullptr;}
FText APersonaHeistVehicle::InteractionLabel_Implementation() const
{return FText::FromString(Locked?TEXT("E — вскрыть машину"):TEXT("E — машина / салон / багажник"));}
void APersonaHeistVehicle::Interact_Implementation(APersonaCharacter* C)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || LiftMounted)return;
    if(Locked){Panel(C);return;}
    if(Seats[0] && Seats[0]->bOffline && GetVelocity().Size()<100)Exit(Seats[0],true);
    const auto Hit=C->Interaction->TraceHit();FName Part=NAME_None;
    for(const auto& P:Visuals)if(P.Value==Hit.GetComponent()){Part=P.Key;break;}
    if(C->Vehicle==this)
    {
        if(Part!=NAME_None){Panel(C);return;}
        Exit(C);return;
    }
    if(Part==TEXT("Trunk") || FVector::DistSquared(C->GetActorLocation(),Marker(TEXT("Cargo")))<FMath::Square(150.f))
    {
        TrunkOpen=true;C->Interaction->ServerLootTarget=this;C->Interaction->ServerLootPart=NAME_None;C->Interaction->ClientOpenLoot(this);return;
    }
    int32 Seat=INDEX_NONE;float Best=FLT_MAX;
    for(int32 I=0;I<4;++I)if(!Seats[I]){const float Dist=FVector::DistSquared(C->GetActorLocation(),Marker(FName(*FString::Printf(TEXT("Entry%d"),I))));if(Dist<Best){Best=Dist;Seat=I;}}
    if(Seat!=INDEX_NONE)Enter(C,Seat);else C->Interaction->ClientFeedback(TEXT("Все места заняты"));
}
void APersonaHeistVehicle::Enter(APersonaCharacter* C,int32 Seat)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || C->Vehicle || Locked || LiftMounted || !Seats.IsValidIndex(Seat) || Seats[Seat] || GetVelocity().Size()>100)return;
    if(FVector::DistSquared(C->GetActorLocation(),Marker(FName(*FString::Printf(TEXT("Entry%d"),Seat))))>FMath::Square(280.f))return;
    C->Weapon->Cancel();C->Interaction->CancelActions();C->Interaction->CloseLoot();Seats[Seat]=C;C->Vehicle=this;C->VehicleSeat=Seat;C->OnRep_Vehicle();C->ForceNetUpdate();
    Doors=0;if(Seat==0){SetOwner(C->Controller);Input=FPersonaVehicleInput();LastInputSequence=-1;Handbrake=true;}ForceNetUpdate();
}
void APersonaHeistVehicle::Exit(APersonaCharacter* C,bool Force)
{
    if(!HasAuthority() || !C || C->Vehicle!=this || (!Force && (LiftMounted || GetVelocity().Size()>100)))return;
    const int32 Seat=C->VehicleSeat;FVector At=Marker(FName(*FString::Printf(TEXT("Entry%d"),Seat)));FHitResult Floor;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(VehicleExit),false,this);Q.AddIgnoredActor(C);
    if(GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,100),At-FVector(0,0,250),ECC_Visibility,Q))At=Floor.ImpactPoint+FVector(0,0,94);
    if(!Force && GetWorld()->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,88),Q)){C->Interaction->ClientFeedback(TEXT("Выход перекрыт"));return;}
    if(C->bGearMouseMode){C->bGearMouseMode=false;if(auto PC=Cast<APersonaPlayerController>(C->Controller))PC->VehicleCursor(false);}
    if(PendingRestore.Seats.IsValidIndex(Seat))PendingRestore.Seats[Seat].Reset();
    if(Seats.IsValidIndex(Seat))Seats[Seat]=nullptr;C->Vehicle=nullptr;C->VehicleSeat=-1;C->OnRep_Vehicle();C->SetActorLocation(At,false,nullptr,ETeleportType::TeleportPhysics);C->ForceNetUpdate();
    if(Seat==0){Input=FPersonaVehicleInput();Handbrake=true;SetOwner(nullptr);}ForceNetUpdate();
}
void APersonaHeistVehicle::ReceiveInput(APersonaCharacter* C,const FPersonaVehicleInput& V,int32 Sequence)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bOffline || C->bTransit || Seats[0]!=C || C->Vehicle!=this || LiftMounted)return;
    if(InputController.Get()!=C->Controller){InputController=C->Controller;LastInputSequence=-1;}
    if(Sequence<=LastInputSequence)return;
    if(!FMath::IsFinite(V.Throttle) || !FMath::IsFinite(V.Brake) || !FMath::IsFinite(V.Clutch) || !FMath::IsFinite(V.Steering))return;
    LastInputSequence=Sequence;LastInput=GetWorld()->GetTimeSeconds();if(V.CabinControls)return;
    Input=V;Input.Throttle=FMath::Clamp(V.Throttle,0.f,1.f);Input.Brake=FMath::Clamp(V.Brake,0.f,1.f);Input.Clutch=FMath::Clamp(V.Clutch,0.f,1.f);Input.Steering=FMath::Clamp(V.Steering,-1.f,1.f);
}
void APersonaHeistVehicle::Action(APersonaCharacter* C,const FString& A,int32 Value)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->Vehicle!=this || C->bTransit)return;
    if(A==TEXT("exit")){Exit(C);return;}
    if(A==TEXT("driver") && !LiftMounted && !Locked && GetVelocity().Size()<100)
    {
        if(Seats[0] && Seats[0]->bOffline)Exit(Seats[0],true);
        if(!Seats[0]){Seats[C->VehicleSeat]=nullptr;Seats[0]=C;C->VehicleSeat=0;C->OnRep_Vehicle();SetOwner(C->Controller);Input=FPersonaVehicleInput();Handbrake=true;LastInputSequence=-1;C->ForceNetUpdate();ForceNetUpdate();}return;
    }
    if(Seats[0]!=C || LiftMounted || Locked)return;
    if(A==TEXT("assist")){if(auto DriverPC=Cast<APersonaPlayerController>(C->Controller))DriverPC->bClutchAssist=Value!=0;return;}
    if(A==TEXT("gear") && Value>=-1 && Value<=5)
    {
        const auto DriverPC=Cast<APersonaPlayerController>(C->Controller);
        if(Value!=0 && Input.Clutch<.8f && !(DriverPC && DriverPC->bClutchAssist)){C->Interaction->ClientFeedback(TEXT("Выжмите сцепление"));return;}
        const float Speed=FVector::DotProduct(GetVelocity(),GetActorForwardVector());
        if((Value<0 && Speed>100) || (Value>0 && Speed< -100)){C->Interaction->ClientFeedback(TEXT("Сначала остановитесь"));return;}
        if(Gear==Value)return;Gear=Value;RPM=FMath::Max(850.f,RPM*.72f);CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent())->SetTargetGear(Gear,true);
    }
    else if(A==TEXT("starter"))
    {
        if(Engine){Engine=false;RPM=0;ForceNetUpdate();return;}
        if(Gear!=0 && Input.Clutch<.8f){C->Interaction->ClientFeedback(TEXT("Для запуска нужна нейтраль или сцепление"));return;}
        Engine=true;RPM=850;StallAge=0;
    }
    else if(A==TEXT("door"))Doors^=1;
    else if(A==TEXT("trunk"))TrunkOpen=!TrunkOpen;
    else if(A==TEXT("handbrake"))Handbrake=!Handbrake;
    ForceNetUpdate();
}
void APersonaHeistVehicle::Panel(APersonaCharacter* C)
{
    if(!C || !C->IsAlive() || C->bTransit || !C->Interaction->CanReachLoot(this))return;
    TArray<FString> Actions;FString Message;int32 Revision=PanelRevision;
    if(Locked)
    {
        auto H=APersonaHeistDirector::Get(GetWorld());if(H && H->State.Elapsed>APersonaTrialDirector::Get(GetWorld())->Definition->HackLimit && H->State.CarId==VehicleId){C->Interaction->ClientFeedback(TEXT("Время взлома истекло"));return;}
        if(!HackOwner.IsEmpty() && HackOwner!=C->PersistentId)
            for(auto Occupant:TActorRange<APersonaCharacter>(GetWorld()))if(Occupant->PersistentId==HackOwner && Occupant->IsAlive() && !Occupant->bOffline && Occupant->Interaction->CanReachLoot(this)){C->Interaction->ClientFeedback(TEXT("Машину уже вскрывает другой игрок"));return;}
        HackOwner=C->PersistentId;Revision=HackPhase*16+HackStep;
        Message=FString::Printf(TEXT("lock|%d|%f|%f|%f"),HackPhase,HackTurn,HackStrain,GetWorld()->GetGameState()->GetServerWorldTimeSeconds()-HackInputAt);
        Actions={TEXT("lock|Отмычка|0")};
    }
    else if(C->Vehicle==this && Seats[0]==C)
    {
        Message=FString::Printf(TEXT("РУЧНОЕ УПРАВЛЕНИЕ\nПередача: %s · %.0f об/мин\nShift — сцепление · W/S — газ/тормоз\n1–5 / R / N — передачи · F — стартер · Space — ручник"),Gear==0?TEXT("N"):Gear<0?TEXT("R"):*FString::FromInt(Gear),RPM);
        Actions={TEXT("starter|Зажигание / стартер|0"),TEXT("clutch|Выжать / отпустить сцепление|0"),TEXT("throttle|Газ + / отпустить|0"),TEXT("brake|Тормоз + / отпустить|0"),TEXT("steer|Руль влево|-1"),TEXT("steer|Руль прямо|0"),TEXT("steer|Руль вправо|1"),TEXT("gear|Нейтраль|0"),TEXT("gear|Задняя|-1"),TEXT("gear|Первая|1"),TEXT("gear|Вторая|2"),TEXT("gear|Третья|3"),TEXT("gear|Четвёртая|4"),TEXT("gear|Пятая|5"),TEXT("handbrake|Ручник|0"),TEXT("door|Водительская дверь|0"),TEXT("trunk|Багажник|0")};
    }
    else if(C->Vehicle==this){Message=TEXT("ПАССАЖИР\nЗа руль можно пересесть после остановки, если место свободно.");Actions={TEXT("driver|Пересесть за руль|0"),TEXT("exit|Выйти|0")};}
    else return;
    C->Interaction->ClientCasino(TEXT("vehicle:")+VehicleId,Revision,Message,Actions);
}
void APersonaHeistVehicle::PanelAction(APersonaCharacter* C,int32 Revision,const FString& A,int32 Value)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || !C->Interaction->CanReachLoot(this))return;
    if(Locked)
    {
        if(A==TEXT("release_lock") && HackOwner==C->PersistentId){HackOwner.Reset();return;}
        if(HackOwner!=C->PersistentId || Revision!=HackPhase*16+HackStep || Value< -90 || Value>90)return;
        auto H=APersonaHeistDirector::Get(GetWorld());if(H && H->State.CarId==VehicleId && H->State.Elapsed>APersonaTrialDirector::Get(GetWorld())->Definition->HackLimit)return;
        const int32 PreviousPhase=HackPhase;const double Now=GetWorld()->GetTimeSeconds();const float Dt=HackInputAt>0?FMath::Clamp(float(Now-HackInputAt),0.f,.15f):.08f;
        if(HackPhase==0)
        {
            if(A!=TEXT("tension") && A!=TEXT("relax"))return;
            const float Target=FRandomStream(GetTypeHash(VehicleId)).FRandRange(-72,72);const float Error=FMath::Abs(Value-Target);const bool Pull=A==TEXT("tension");
            const float Allowed=FMath::Clamp(1.f-Error/75.f,.05f,1.f);
            HackTurn=FMath::FInterpConstantTo(HackTurn,Pull?Allowed:0,Dt,Pull?1.2f:2.f);HackStrain=FMath::Clamp(HackStrain+Dt*(Pull && Error>8?1.2f:-1.8f),0.f,1.f);
            if(HackStrain>=1){HackTurn=0;HackStrain=.3f;C->Interaction->ClientFeedback(TEXT("Слишком сильное натяжение. Ослабьте и измените угол."));}
            if(Pull && Error<=8 && HackTurn>.9f){HackPhase=1;HackTurn=HackStrain=0;HackInputAt=Now;}
            else HackInputAt=Now;
        }
        else if(HackPhase==1 && A==TEXT("contact"))
        {
            const float Needle=(FMath::Sin((Now-HackInputAt)*2.8f)+1)*.5f;
            if(Needle>=.66f && Needle<=.84f){HackPhase=2;Locked=false;GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();C->Interaction->ClientCasino(TEXT("vehicle:")+VehicleId,32,TEXT("Машина открыта. Садитесь за руль · F — стартер."),{});return;}
            C->Interaction->ClientFeedback(TEXT("Контакт не замкнулся. Попробуйте ещё раз."));
        }else return;
        if(HackPhase!=PreviousPhase)GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();
        const FString Message=FString::Printf(TEXT("lock|%d|%f|%f|%f"),HackPhase,HackTurn,HackStrain,GetWorld()->GetGameState()->GetServerWorldTimeSeconds()-HackInputAt);
        C->Interaction->ClientCasino(TEXT("lockupdate:")+VehicleId,HackPhase*16+HackStep,Message,{TEXT("lock|Отмычка|0")});return;
    }
    if(C->Vehicle!=this || (Seats[0]!=C && A!=TEXT("driver") && A!=TEXT("exit")) || Revision!=PanelRevision)return;
    ++PanelRevision;
    if(A==TEXT("clutch"))Input.Clutch=1-Input.Clutch;
    else if(A==TEXT("throttle"))Input.Throttle=Input.Throttle>.1f?0:.5f;
    else if(A==TEXT("brake"))Input.Brake=1-Input.Brake;
    else if(A==TEXT("steer"))Input.Steering=FMath::Clamp(Value,-1,1);
    else Action(C,A,Value);
    LastInput=GetWorld()->GetTimeSeconds();Panel(C);
}
void APersonaHeistVehicle::SimulateDrivetrain(float Delta)
{
    auto M=CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
    const float Speed=FVector::DotProduct(GetVelocity(),GetActorForwardVector())*.01f;
    const float Ratios[]={0,4.6f,2.55f,1.65f,1.2f,.95f};const float Ratio=Gear<0?-7.5f:Ratios[FMath::Clamp(Gear,0,5)];float EffectiveClutch=Input.Clutch;if(auto Driver=Seats[0];Driver)if(auto PC=Cast<APersonaPlayerController>(Driver->Controller);PC && PC->bClutchAssist && Gear!=0 && FMath::Abs(Speed)<4)EffectiveClutch=FMath::Max(EffectiveClutch,1.f-FMath::Clamp(FMath::Abs(Speed)/4.f+Input.Throttle*.3f,.0f,1.f));const float Coupling=(1-EffectiveClutch)*(Gear!=0?1:0);
    if(!Seats[0] || !Seats[0]->IsAlive() || Seats[0]->bOffline || GetWorld()->GetTimeSeconds()-LastInput>.6){Input=FPersonaVehicleInput();Handbrake=true;}
    const float WheelRPM=FMath::Abs(Speed)/(.31f*2*PI)*60*FMath::Abs(Ratio)*6.5f;
    if(Engine)
    {
        const float FreeRPM=850+Input.Throttle*4800;RPM=FMath::FInterpTo(RPM,FMath::Lerp(FreeRPM,WheelRPM,Coupling),Delta,5);
        if(Coupling>.85f && RPM<550){StallAge+=Delta;if(StallAge>.35f){Engine=false;RPM=0;}}
        else StallAge=0;
    }
    else RPM=FMath::FInterpTo(RPM,0,Delta,5);
    // The manual engine loses torque near its redline; first gear cannot keep
    // accelerating indefinitely merely because Chaos' automatic engine is off.
    const float TorqueCurve=RPM<3200?FMath::GetMappedRangeValueClamped(FVector2D(850,3200),FVector2D(.8f,1.f),RPM):FMath::GetMappedRangeValueClamped(FVector2D(3200,6200),FVector2D(1.f,0.f),RPM);
    const float Torque=Engine? (20+Input.Throttle*150)*TorqueCurve*Ratio*6.5f*Coupling*.5f:0;
    M->SetSteeringInput(Input.Steering);M->SetThrottleInput(0);M->SetBrakeInput(0);M->SetHandbrakeInput(false);
    for(int32 I=0;I<4;++I)
    {
        M->SetTorqueCombineMethod(ETorqueCombineMethod::Override,I);M->SetDriveTorque(I>=2?Torque:0,I);
        const float EngineBrake=Gear!=0 && Coupling>.2f && Input.Throttle<.05f?35*FMath::Abs(Ratio):0;
        M->SetBrakeTorque(Input.Brake*1400+(Handbrake && I>=2?2200:0)+EngineBrake,I);
    }
    float Mass=1100;for(auto C:Seats)if(C)Mass+=80;for(const auto& R:Loot->Items)Mass+=R.Quantity*(R.Definition.Contains(TEXT("Banknote"))?.001f:1.5f);
    M->Mass=Mass;
    if(FMath::Abs(GetMesh()->GetMass()-Mass)>1)GetMesh()->SetMassOverrideInKg(NAME_None,Mass,true);
}
void APersonaHeistVehicle::Tick(float Delta)
{
    Super::Tick(Delta);if(!Definition)return;
    if(!HasAuthority())
    {
        if(LiftMounted)HasNetTarget=false;
        else if(HasNetTarget){NetAge+=Delta;const FVector Goal=NetTarget.GetLocation()+NetVelocity*FMath::Min(NetAge,.08f);SetActorLocationAndRotation(FMath::VInterpTo(GetActorLocation(),Goal,Delta,18),FMath::RInterpTo(GetActorRotation(),NetTarget.Rotator(),Delta,18),false,nullptr,ETeleportType::TeleportPhysics);GetRootComponent()->ComponentVelocity=NetVelocity;}
    }
    if(HasAuthority() && Restoring)
    {
        auto D=APersonaTrialDirector::Get(GetWorld());bool Ready=!D || !D->Running() || D->ArenaReady();
        FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(VehicleRestore),false,this);
        if(Ready && (LiftMounted || GetWorld()->LineTraceSingleByChannel(Hit,GetActorLocation()+FVector(0,0,80),GetActorLocation()-FVector(0,0,160),ECC_Visibility,Q)))
        {Restoring=false;GetMesh()->SetSimulatePhysics(!LiftMounted);if(!LiftMounted)CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent())->RecreatePhysicsState();GetMesh()->SetPhysicsLinearVelocity(PendingRestore.Velocity);GetMesh()->SetPhysicsAngularVelocityInDegrees(PendingRestore.AngularVelocity);}
    }
    if(HasAuthority())
    {
        // A reconnect possesses the same persistent character with a new controller.
        if(Seats[0] && GetOwner()!=Seats[0]->Controller)SetOwner(Seats[0]->Controller);
        if(!LiftMounted && !Restoring)SimulateDrivetrain(FMath::Min(Delta,.05f));
        for(int32 I=0;I<Seats.Num();++I)if(Seats[I] && !Seats[I]->IsAlive())Exit(Seats[I],true);
        for(int32 I=0;I<PendingRestore.Seats.Num() && I<4;++I)if(!Seats[I] && !PendingRestore.Seats[I].IsEmpty())
            for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)if(It->PersistentId==PendingRestore.Seats[I]){Seats[I]=*It;It->Vehicle=this;It->VehicleSeat=I;It->OnRep_Vehicle();PendingRestore.Seats[I].Reset();break;}
    }
    EngineAudio->SetPitchMultiplier(FMath::Clamp(.6f+RPM/3500.f,.6f,2.4f));EngineAudio->SetVolumeMultiplier(Engine?.13f+Input.Throttle*.12f:0);if(Engine && !EngineAudio->IsPlaying())EngineAudio->Play();else if(!Engine && EngineAudio->IsPlaying())EngineAudio->Stop();
    auto M=CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
    const FName Wheels[]={TEXT("Wheel_FL"),TEXT("Wheel_FR"),TEXT("Wheel_RL"),TEXT("Wheel_RR")};
    if(HasAuthority())WheelOffsets.SetNum(4);
    const float Rolled=FVector::DotProduct(GetActorLocation()-LastVisualPosition,GetActorForwardVector());
    if(HasVisualPosition && FMath::Abs(Rolled)<1000)VisualWheelAngle=FMath::Fmod(VisualWheelAngle+Rolled/(31*2*PI)*360,360);
    LastVisualPosition=GetActorLocation();HasVisualPosition=true;
    for(int32 I=0;I<4;++I)if(auto V=Visuals.FindRef(Wheels[I]))
    {
        const auto Part=Definition->Parts.FindByPredicate([&](const auto& P){return P.Name==Wheels[I];});FVector P=Part?Part->Offset:FVector::ZeroVector;
        float Spin=VisualWheelAngle,Steer=I<2?Input.Steering*40:0;
        if(HasAuthority() && M->Wheels.IsValidIndex(I) && M->Wheels[I]){Spin=M->Wheels[I]->GetRotationAngle();Steer=M->Wheels[I]->GetSteerAngle();WheelOffsets[I]=M->Wheels[I]->GetSuspensionOffset();}
        if(WheelOffsets.IsValidIndex(I))P.Z+=WheelOffsets[I];
        V->SetRelativeLocationAndRotation(P,FRotator(Spin,Steer,0));
    }
    for(const auto& P:Visuals)
    {
        const FString N=P.Key.ToString();if(N.StartsWith(TEXT("Wheel_")))continue;
        if(N.StartsWith(TEXT("Door_")))
        {
            const int32 Seat=N==TEXT("Door_FL")?0:N==TEXT("Door_FR")?1:N==TEXT("Door_RL")?2:3;
            const float OutwardYaw=Seat%2==0?65.f:-65.f;
            P.Value->SetRelativeRotation(FRotator(0,(Doors & (1<<Seat))?OutwardYaw:0.f,0));
        }
        else if(N==TEXT("Trunk"))P.Value->SetRelativeRotation(FRotator(TrunkOpen?-65:0,0,0));
        else if(N==TEXT("Ignition"))P.Value->SetRelativeRotation(FRotator(0,Engine?30:0,0));
        else if(N==TEXT("Steering"))P.Value->SetRelativeRotation(FRotator(0,0,-Input.Steering*180));
        else if(N==TEXT("Clutch") || N==TEXT("Brake") || N==TEXT("Throttle"))P.Value->SetRelativeRotation(FRotator((N==TEXT("Clutch")?Input.Clutch:N==TEXT("Brake")?Input.Brake:Input.Throttle)*-25,0,0));
        else if(N==TEXT("Gear"))P.Value->SetRelativeRotation(FRotator(Gear==0?0:Gear%2?-15:15,Gear<0?-20:Gear<=2?20:Gear<=4?0:-20,0));
        else if(N==TEXT("Handbrake"))P.Value->SetRelativeRotation(FRotator(Handbrake?-30:0,0,0));
    }
}
void APersonaHeistVehicle::SetLift(bool Mount,const FTransform& Platform)
{
    if(!HasAuthority())return;LiftMounted=Mount;
    if(Mount){LiftRelative=GetActorTransform().GetRelativeTransform(Platform);GetVehicleMovementComponent()->DestroyPhysicsState();GetMesh()->SetSimulatePhysics(false);Input=FPersonaVehicleInput();Handbrake=true;}
    else{GetMesh()->SetSimulatePhysics(true);GetVehicleMovementComponent()->RecreatePhysicsState();GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);}
    ForceNetUpdate();
}
void APersonaHeistVehicle::Capture(FPersonaVehicleRecord& R) const
{
    R.LiftMounted=LiftMounted;R.LiftRelative=LiftRelative;R.Id=VehicleId;R.TrialRun=TrialRun;R.Transform=GetActorTransform();R.Velocity=GetMesh()->GetPhysicsLinearVelocity();R.AngularVelocity=GetMesh()->GetPhysicsAngularVelocityInDegrees();R.Owned=Owned;R.Locked=Locked;R.Engine=Engine;R.Handbrake=Handbrake;R.RPM=RPM;R.Gear=Gear;R.Doors=Doors;R.Trunk=TrunkOpen;R.Cargo=Loot->Items;R.HackPhase=HackPhase;R.HackStep=HackStep;R.HackSequence=HackSequence;R.HackTurn=HackTurn;R.HackStrain=HackStrain;R.HackClock=HackPhase==1?GetWorld()->GetTimeSeconds()-HackInputAt:0;
    for(auto C:Seats)R.Seats.Add(C?C->PersistentId:FString());
}
void APersonaHeistVehicle::Restore(const FPersonaVehicleRecord& R)
{
    LiftMounted=R.LiftMounted;LiftRelative=R.LiftRelative;VehicleId=R.Id;TrialRun=R.TrialRun;Owned=R.Owned;Locked=R.Locked;Engine=R.Engine;Handbrake=R.Handbrake;RPM=R.RPM;Gear=R.Gear;Doors=R.Doors;TrunkOpen=R.Trunk;Loot->Items=R.Cargo;HackPhase=R.HackPhase;HackStep=R.HackStep;HackSequence=R.HackSequence;HackTurn=R.HackTurn;HackStrain=R.HackStrain;HackInputAt=GetWorld()->GetTimeSeconds()-R.HackClock;PendingRestore=R;Restoring=true;GetMesh()->SetSimulatePhysics(false);SetActorTransform(R.Transform,false,nullptr,ETeleportType::TeleportPhysics);
}

void APersonaHeistVehicle::OnRep_ReplicatedMovement()
{
    if(HasAuthority())return;if(LiftMounted){HasNetTarget=false;return;}
    NetTarget=FTransform(GetReplicatedMovement().Rotation,GetReplicatedMovement().Location);NetVelocity=GetReplicatedMovement().LinearVelocity;NetAge=0;
    if(!HasNetTarget || FVector::DistSquared(GetActorLocation(),NetTarget.GetLocation())>FMath::Square(1500.f))SetActorTransform(NetTarget,false,nullptr,ETeleportType::TeleportPhysics);
    HasNetTarget=true;
}
