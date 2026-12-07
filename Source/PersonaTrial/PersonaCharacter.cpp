#include "PersonaCharacter.h"
#include "PersonaCasinoTables.h"
#include "PersonaHeists.h"
#include "PersonaProgression.h"
#include "PersonaBattle.h"
#include "PersonaBattleArena.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Components/BoxComponent.h"
#include "PersonaFramework.h"
#include "PersonaAttributes.h"
#include "PersonaInteraction.h"
#include "PersonaSurvival.h"
#include "PersonaHub.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "PersonaWeapon.h"
#include "PersonaLoot.h"
#include "PersonaCatalog.h"
#include "PersonaAI.h"
#include "PersonaMovement.h"
#include "PhysicsEngine/PhysicalAnimationComponent.h"
#include "PhysicsEngine/BodyInstance.h"
#include "Engine/DamageEvents.h"
#include "BrainComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/AudioComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InputActionValue.h"
#include "Perception/AISense_Hearing.h"
#include "Net/UnrealNetwork.h"
#include "AbilitySystemComponent.h"

void UPersonaVoiceTalker::OnTalkingBegin(UAudioComponent* Audio)
{
    PlayingAudio = Audio; bTalking = true;
    if (Audio) Audio->SetVolumeMultiplier(OutputVolume);
    Super::OnTalkingBegin(Audio);
}
void UPersonaVoiceTalker::OnTalkingEnd() { bTalking = false; PlayingAudio = nullptr; Super::OnTalkingEnd(); }
void UPersonaVoiceTalker::SetOutputVolume(float Value)
{
    OutputVolume = Value;
    if (PlayingAudio) PlayingAudio->SetVolumeMultiplier(Value);
}

APersonaCharacter::APersonaCharacter(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer.SetDefaultSubobjectClass<UPersonaMovement>(ACharacter::CharacterMovementComponentName))
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    SetNetUpdateFrequency(30);
    GetCapsuleComponent()->InitCapsuleSize(32, 90);
    BaseEyeHeight = 68;
    CrouchedEyeHeight = 45;
    GetCharacterMovement()->SetCrouchedHalfHeight(60);
    GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
    GetCharacterMovement()->MaxWalkSpeedCrouched = 280;
    GetCharacterMovement()->MaxAcceleration = 4200;
    GetCharacterMovement()->BrakingDecelerationWalking = 5200;
    GetCharacterMovement()->GroundFriction = 6;
    GetCharacterMovement()->JumpZVelocity = 420;
    GetCharacterMovement()->AirControl = 0.55f;
    GetCharacterMovement()->GetNavAgentPropertiesRef().bCanCrouch = true;
    GetMesh()->SetRelativeLocation(FVector(0, 0, -90));
    GetMesh()->SetRelativeRotation(FRotator(0, -90, 0));
    GetMesh()->SetOwnerNoSee(true);
    // The camera-relative arms use a different pose from the full body. Do not
    // project the hidden head/body across them with conventional shadow maps.
    // The visible third-person body still casts shadows for other participants.
    GetMesh()->SetCastHiddenShadow(false);
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    GetMesh()->SetRenderCustomDepth(true);
    GetMesh()->SetCustomDepthStencilValue(1);
    GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0, 0, 68));
    Camera->bUsePawnControlRotation = false;
    Camera->FieldOfView = 100;
    Camera->SetEnableFirstPersonFieldOfView(true);
    Camera->SetFirstPersonFieldOfView(90);
    Camera->SetEnableFirstPersonScale(true);
    Camera->SetFirstPersonScale(.35f);
    FirstPersonArms = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("FirstPersonArms"));
    FirstPersonArms->SetupAttachment(Camera);
    FirstPersonArms->SetRelativeLocation(FVector(0, 0, -158));
    FirstPersonArms->SetRelativeRotation(FRotator(0, -90, 0));
    FirstPersonArms->SetOnlyOwnerSee(true);
    FirstPersonArms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    FirstPersonArms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    FirstPersonArms->SetCastShadow(false);
    FirstPersonArms->SetBoundsScale(3.f);
    FirstPersonArms->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Interaction = CreateDefaultSubobject<UPersonaInteraction>(TEXT("Interaction"));
    Weapon=CreateDefaultSubobject<UPersonaWeapon>(TEXT("Weapon"));
    Loot=CreateDefaultSubobject<UPersonaLoot>(TEXT("Loot")); Loot->bDeposit=false;
    PhysicalAnimation=CreateDefaultSubobject<UPhysicalAnimationComponent>(TEXT("PhysicalAnimation"));
    Voice = CreateDefaultSubobject<UPersonaVoiceTalker>(TEXT("Voice"));
    VoiceOrigin = CreateDefaultSubobject<USceneComponent>(TEXT("VoiceOrigin"));
    VoiceOrigin->SetupAttachment(GetMesh(), TEXT("head"));
    NPCAbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("NPCAbilitySystem"));
    NPCAbilitySystem->SetIsReplicated(true);
    NPCAbilitySystem->SetReplicationMode(EGameplayEffectReplicationMode::Minimal);
    NPCAttributes = CreateDefaultSubobject<UPersonaAttributes>(TEXT("NPCAttributes"));
}
void APersonaCharacter::BeginPlay()
{
    Super::BeginPlay(); InitializeAbilities();
    if(!bNPC) if(auto Physics=LoadObject<UPhysicsAsset>(nullptr,TEXT("/Game/Persona/Characters/PHYS_NPC.PHYS_NPC"))) GetMesh()->SetPhysicsAsset(Physics,true);
    if (HasAuthority() && bNPC && PersistentId.IsEmpty()) PersistentId = FGuid::NewGuid().ToString(EGuidFormats::Digits);
    GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
    GetMesh()->SetOwnerNoSee(!bNPC);
    FirstPersonArms->SetVisibility(false);
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    GetMesh()->SetCollisionResponseToAllChannels(ECR_Ignore);
    GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Ignore);
    if(!bNPC) GetCapsuleComponent()->SetCollisionObjectType(ECC_GameTraceChannel2);
    InitializeHitVolumes();
    PhysicalAnimation->SetSkeletalMeshComponent(GetMesh());
    if(bNPC)
    {
        const auto Profile=CombatSettings(); auto Move=GetCharacterMovement();
        bUseControllerRotationYaw=false; Move->bUseControllerDesiredRotation=true;
        Move->bOrientRotationToMovement=false; Move->RotationRate=FRotator(0,Profile->TurnRate,0);
        Move->MaxAcceleration=Profile->Acceleration; Move->BrakingDecelerationWalking=Profile->Braking;
        Move->bUseSeparateBrakingFriction=true; Move->BrakingFriction=0;
        Move->GroundFriction=2; Move->GetNavMovementProperties()->bUseAccelerationForPaths=true;
        Move->SetCrouchedHalfHeight(Profile->CrouchHalfHeight);
        Move->NetworkSmoothingMode=ENetworkSmoothingMode::Exponential;
        NPCMoveSpeed=Profile->PatrolSpeed;
    }
    if (!bNPC) GetWorldTimerManager().SetTimer(VoiceRegistration, this, &ThisClass::RegisterVoice, 0.5f, true);
    // Initial replication may deliver an already dead pawn before BeginPlay.
    // Reapply the corpse after living collision/animation setup has completed.
    if(bDead) { bDeathInitialized=false;OnRep_Dead(); }
}
void APersonaCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
    if (HasAuthority() && Interaction) Interaction->ReleaseAll();
    GetWorldTimerManager().ClearTimer(VoiceRegistration);
    if (InputSubsystem.IsValid() && IsValid(Mapping)) InputSubsystem->RemoveMappingContext(Mapping);
    Super::EndPlay(Reason);
}
void APersonaCharacter::PossessedBy(AController* NewController) { Super::PossessedBy(NewController); InitializeAbilities(); Weapon->ResetSequence(); }
void APersonaCharacter::OnRep_PlayerState() { Super::OnRep_PlayerState(); InitializeAbilities(); }
void APersonaCharacter::ClientResumeMovement_Implementation(bool Crouched, FVector Velocity)
{
    GetCharacterMovement()->bWantsToCrouch = Crouched;
    if (Crouched) Crouch(); else UnCrouch();
    GetCharacterMovement()->Velocity = Velocity;
}
UAbilitySystemComponent* APersonaCharacter::GetAbilitySystemComponent() const
{
    if (auto PS = GetPlayerState<APersonaPlayerState>()) return PS->AbilitySystem;
    return NPCAbilitySystem;
}
const UPersonaAttributes* APersonaCharacter::GetVitals() const
{
    if (auto PS = GetPlayerState<APersonaPlayerState>()) return PS->Attributes;
    return NPCAttributes;
}
bool APersonaCharacter::IsAlive() const { return !bDead && !bSpectator && GetVitals() && GetVitals()->GetHealth() > 0; }
void APersonaCharacter::InitializeAbilities()
{
    if (UAbilitySystemComponent* ASC = GetAbilitySystemComponent())
        ASC->InitAbilityActorInfo(GetPlayerState() ? static_cast<AActor*>(GetPlayerState()) : this, this);
    if (!bNPC && HasActorBegunPlay())
    {
        bVoiceRegistered = false;
        GetWorldTimerManager().SetTimer(VoiceRegistration,this,&ThisClass::RegisterVoice,.5f,true);
    }
}
void APersonaCharacter::RegisterVoice()
{
    if (bVoiceRegistered || !GetPlayerState() || !GetPlayerState()->GetUniqueId().IsValid()) return;
    Voice->Settings.ComponentToAttachTo = VoiceOrigin;
    USoundAttenuation* Attenuation = NewObject<USoundAttenuation>(Voice);
    Attenuation->Attenuation.bAttenuate = true;
    Attenuation->Attenuation.bSpatialize = true;
    Attenuation->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
    Attenuation->Attenuation.AttenuationShapeExtents = FVector(100);
    Attenuation->Attenuation.FalloffDistance = 2400;
    Attenuation->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
    Voice->Settings.AttenuationSettings = Attenuation;
    Voice->RegisterWithPlayerState(GetPlayerState());
    bVoiceRegistered = true;
    GetWorldTimerManager().ClearTimer(VoiceRegistration);
}
void APersonaCharacter::Tick(float Delta)
{
    Super::Tick(Delta);
    if(bAdminFly && !StationaryInteraction() && IsLocallyControlled() && IsAlive())
        if(auto PC=Cast<APersonaPlayerController>(Controller);PC && !PC->IsPanelOpen() && !PC->IsPauseOpen())
            AddMovementInput(FVector::UpVector,(PC->IsInputKeyDown(EKeys::SpaceBar)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::LeftControl)?1.f:0.f));
    if(Vehicle)TickVehicle(Delta);
    UpdateView(Delta);
    if(HasAuthority()) UpdateMelee(Delta);
    FirstPersonArms->SetVisibility(!Vehicle && !CasinoTable && !bNPC && IsAlive() && ((Interaction->Held && !Interaction->Held->bStowed) || Interaction->bCarryingFlag || bShowActionHands));
    if(Interaction->bCharging && (Interaction->ChargedItem!=Interaction->Held || !IsAlive())) Interaction->CancelActions();
    if(Interaction->LootTarget && !Interaction->CanReachLoot(Interaction->LootTarget)) Interaction->CloseLoot();
    if(bDead) TickCorpse(Delta);
    if(!bDead && HitAge>0) { HitAge-=Delta; GetMesh()->SetAllBodiesPhysicsBlendWeight(FMath::Clamp(HitAge/.35f,0.f,1.f)*.45f); if(HitAge<=0) { GetMesh()->SetAllBodiesSimulatePhysics(false); GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly); } }
    // Step phase follows travelled distance and stops in the air.
    const bool Grounded = GetCharacterMovement()->IsMovingOnGround();
    if (Grounded) HandMotionTime = FMath::Fmod(HandMotionTime + Delta * GetVelocity().Size2D() * (bSprinting ? .016f : .021f), 2*PI);
    HandAirOffset = FMath::FInterpTo(HandAirOffset, Grounded ? 0.f : FMath::Clamp(-GetVelocity().Z * .004f,-1.2f,1.2f),Delta,8.f);
    HandMoveAlpha = FMath::FInterpTo(HandMoveAlpha, IsAlive() && !bOffline ? (Grounded ? FMath::Clamp(GetVelocity().Size2D() / WalkSpeed, 0.f, 1.f) : HandMoveAlpha) : 0.f, Delta, 6.f);
    CarryAlpha = FMath::FInterpTo(CarryAlpha, (Interaction->Held || Interaction->bCarryingFlag) ? 1.f : 0.f, Delta, 10.f);
    if (HasAuthority() && Interaction->Held)
    {
        const FVector Start = GetPawnViewLocation();
        const FRotator Aim = GetBaseAimRotation();
        FHitResult Hit; FCollisionQueryParams Params(SCENE_QUERY_STAT(CarrySpace), false, this);
        Params.AddIgnoredActor(Interaction->Held);
        const FVector End = Start + Aim.RotateVector(FVector(65,0,-23));
        GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(23), Params);
        CarryDistance = Hit.bBlockingHit ? FMath::Clamp(65.f * Hit.Time, 28.f, 65.f) : 65.f;
    }
    if (HasAuthority())
    {
        if(bAdminFreezeVitals && IsAlive()) { Water=100; SetVitals(GetVitals()->GetHealth(),100,100); }
        FootstepTime += Delta; VitalsTime += Delta;
        if(!bNPC && !bOffline && !bTransit && IsAlive() && !bAdminFreezeVitals)
        {
            ThirstStep+=Delta;
            if(ThirstStep>=1.f)
            {
                Water=FMath::Max(0.f,Water-ThirstStep/15.f); ThirstStep=0;
                if(Water<=0)
                {
                    bDryCollapse=GetActorLocation().Z>-5000 && !bTransit && GetWorld()->GetMapName().Contains(TEXT("L_Hub"));
                    UGameplayStatics::ApplyDamage(this,GetVitals()->GetMaxHealth()+1,nullptr,this,UDamageType::StaticClass());
                }
            }
        }
        if (GetVelocity().Size2D() > 30 && !GetCharacterMovement()->IsFalling() && FootstepTime > (bSprinting ? 0.3f : 0.55f))
        {
            FootstepTime = 0;
            UAISense_Hearing::ReportNoiseEvent(this, GetActorLocation(), bIsCrouched ? 0.12f : (bSprinting ? 1.f : 0.45f), this, 1800, TEXT("Footstep"));
        }
        if (!bNPC && !bOffline && IsAlive() && VitalsTime >= 0.2f)
        {
            const float Change = bSprinting && GetVelocity().Size2D() > 20 ? -10.f : 8.f;
            auto ASC = GetAbilitySystemComponent();
            ASC->SetNumericAttributeBase(UPersonaAttributes::GetStaminaAttribute(), FMath::Clamp(GetVitals()->GetStamina() + Change * VitalsTime, 0.f, 100.f));
            VitalsTime = 0;
            if (GetVitals()->GetStamina() <= 0 && bSprinting) { bSprinting = false; OnRep_Sprinting(); }
        }
    }
}
float APersonaCharacter::TakeDamage(float Damage, const FDamageEvent& Event, AController* EventInstigator, AActor* Causer)
{
    if(bAdminGod) return 0;
    if(auto A=APersonaBattleArena::Get(GetWorld()); A && !A->AllowsDamage()) return 0;
    if(bTransit && GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>()->ClosingCabin()) return 0;
    if (!HasAuthority() || !IsAlive() || !FMath::IsFinite(Damage) || Damage <= 0) return 0;
    if (auto GM = GetWorld()->GetAuthGameMode<APersonaGameMode>())
    {
        if (!GM->CanDamage(EventInstigator, GetController())) return 0;
        if (bOffline && !GM->bFriendlyFire && EventInstigator)
            if (auto Attacker = EventInstigator->GetPlayerState<APersonaPlayerState>(); Attacker && Attacker->Team == SavedTeam) return 0;
    }
    if(auto H=APersonaHeistDirector::Get(GetWorld());H && EventInstigator)H->Alarm(Cast<APersonaCharacter>(EventInstigator->GetPawn()));
    auto ASC = GetAbilitySystemComponent();
    FGameplayEffectContextHandle Context = ASC->MakeEffectContext(); Context.AddInstigator(Causer, Causer);
    FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UPersonaDamageEffect::StaticClass(), 1, Context);
    Spec.Data->SetSetByCallerMagnitude(FName(TEXT("Damage")), -Damage);
    ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
    FName Bone=TEXT("spine_02"); FVector Direction=Causer ? (GetActorLocation()-Causer->GetActorLocation()).GetSafeNormal() : GetActorForwardVector();
    if(Event.IsOfType(FPointDamageEvent::ClassID)) { const auto& Point=static_cast<const FPointDamageEvent&>(Event); Bone=Point.HitInfo.BoneName; Direction=Point.ShotDirection; }
    if(GetVitals()->GetHealth()<=0)
    {
        DeathState.Start=ServerTime(); DeathState.BlendDelay=GetCharacterMovement()->IsMovingOnGround() && !bIsCrouched && !Traversal.Active ? .18f : 0.f;
        DeathState.Velocity=GetVelocity(); DeathState.Bone=Bone;
        DeathState.Point=Event.IsOfType(FPointDamageEvent::ClassID) ? FVector(static_cast<const FPointDamageEvent&>(Event).HitInfo.ImpactPoint) : GetMesh()->GetBoneLocation(Bone);
        DeathState.Impulse=Direction.GetSafeNormal()*FMath::Clamp(Damage*12.f,150.f,1800.f);
        DeathState.BoneLocalPoint=GetMesh()->GetBoneTransform(Bone).InverseTransformPosition(DeathState.Point);
        ++DeathState.Generation;
        // Bound the impulse by body mass for players as well as NPCs.
        {
            const auto Body=GetMesh()->GetBodyInstance(Bone);
            const float BodyMass=Body ? Body->GetBodyMass() : 8.f;
            const float TotalMass=GetMesh()->GetMass();
            DeathState.Impulse=Direction.GetSafeNormal()*FMath::Min(float(DeathState.Impulse.Size()),
                FMath::Min(BodyMass*CombatSettings()->ImpactBodyDeltaSpeed,TotalMass*CombatSettings()->ImpactTotalDeltaSpeed));
        }
        const FVector Local=GetActorRotation().UnrotateVector(Direction);
        DeathState.Variant=FMath::Abs(Local.X)>FMath::Abs(Local.Y) ? (Local.X>0 ? 0 : 1) : (Local.Y>0 ? 2 : 3);
        if(Vehicle)Vehicle->Exit(this,true);
        if(CasinoTable)CasinoTable->Leave(this,true);
        bDead=true;
        for(auto P:Interaction->Slots) if(P) { Loot->Items.Add(UPersonaLoot::Capture(P)); P->Destroy(); }
        Interaction->Slots.Init(nullptr,PersonaInventory::SlotCount); Interaction->Held=nullptr;
        if(bNPC)
        {
            if(auto Catalog=UPersonaItemCatalog::Get()) for(const auto& Ref:Catalog->Items)
                if(auto Item=Ref.LoadSynchronous(); Item && Item->NPCDropChance>0)
                {
                    FRandomStream Drops(GetTypeHash(PersistentId+Ref.ToSoftObjectPath().ToString()));
                    if(Drops.FRand()<Item->NPCDropChance) Loot->Add(Item->GetPathName(),Drops.RandRange(FMath::Max(1,Item->NPCDropMin),FMath::Max(Item->NPCDropMin,Item->NPCDropMax)));
                }
        }
        OnRep_Dead(); ForceNetUpdate();
    }
    if(!bDead) ReactToDamage(Bone,Direction,Damage);
    if(!bNPC) ClientDamageFeedback(Damage,Direction);
    if(auto AI=Cast<APersonaAIController>(Controller); AI && !bDead) AI->NotifyDamage(EventInstigator ? EventInstigator->GetPawn() : Causer);
    return Damage;
}
void APersonaCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps); DOREPLIFETIME(APersonaCharacter, bSprinting);
    DOREPLIFETIME(APersonaCharacter, bOffline); DOREPLIFETIME(APersonaCharacter, PersistentId);
    DOREPLIFETIME(APersonaCharacter,CasinoCashier);DOREPLIFETIME_CONDITION(APersonaCharacter,CasinoPeeking,COND_SkipOwner);DOREPLIFETIME(APersonaCharacter,Vehicle);DOREPLIFETIME(APersonaCharacter,VehicleSeat);DOREPLIFETIME(APersonaCharacter,CasinoTable);DOREPLIFETIME(APersonaCharacter,CasinoSeat);DOREPLIFETIME_CONDITION(APersonaCharacter,CasinoGripPiece,COND_SkipOwner);DOREPLIFETIME_CONDITION(APersonaCharacter,CasinoGripTarget,COND_SkipOwner);DOREPLIFETIME_CONDITION(APersonaCharacter,CasinoGripAmount,COND_SkipOwner);
    DOREPLIFETIME(APersonaCharacter, SavedTeam); DOREPLIFETIME(APersonaCharacter, CarryDistance);
    DOREPLIFETIME(APersonaCharacter, OfflineView);
    DOREPLIFETIME(APersonaCharacter,bAdminFly); DOREPLIFETIME(APersonaCharacter,Water); DOREPLIFETIME(APersonaCharacter,bDryCollapse); DOREPLIFETIME(APersonaCharacter,bDead); DOREPLIFETIME(APersonaCharacter,bSpectator); DOREPLIFETIME(APersonaCharacter,bTransit);
    DOREPLIFETIME(APersonaCharacter,DamageScale); DOREPLIFETIME_CONDITION(APersonaCharacter,CorpsePose,COND_InitialOnly); DOREPLIFETIME(APersonaCharacter,DeathState); DOREPLIFETIME(APersonaCharacter,CorpseFrame); DOREPLIFETIME_CONDITION(APersonaCharacter,CorpseMeshTransform,COND_InitialOnly);
    DOREPLIFETIME(APersonaCharacter,AttackState); DOREPLIFETIME(APersonaCharacter,Reaction);
    DOREPLIFETIME(APersonaCharacter,LegImpairedUntil); DOREPLIFETIME(APersonaCharacter,NPCMoveSpeed); DOREPLIFETIME(APersonaCharacter,Traversal);
}
FRotator APersonaCharacter::GetBaseAimRotation() const
{
    // CameraManager includes cosmetic bob, lean and damage impulses. Never feed
    // that presentation back into next frame's aim or authoritative ballistics.
    return bOffline ? OfflineView : Controller ? Controller->GetControlRotation() : Super::GetBaseAimRotation();
}
FTransform APersonaCharacter::GetCarryTransform(bool FirstPerson) const
{
    if(Interaction->bCarryingFlag) return FTransform(GetActorRotation(),PersonaForest::CarryCenter(*this));
    const auto Item = Interaction->Held;
    FTransform Local = Item ? Item->CarryLocal() : FTransform(FVector(65,0,-23));
    if (FirstPerson) return Local * Camera->GetComponentTransform();
    FRotator Aim = GetBaseAimRotation(); Aim.Pitch = FMath::ClampAngle(Aim.Pitch,-55.f,25.f);
    // Collision retracts the world representation. The owner's camera-space
    // viewmodel never consumes delayed replicated obstruction distances.
    FVector Offset=Local.GetLocation(); Offset.X -= FMath::Max(0.f,65.f-CarryDistance);
    Local.SetLocation(Offset);
    return Local * FTransform(Aim,GetPawnViewLocation());
}
void APersonaCharacter::SetVitals(float Health, float Stamina, float Hunger)
{
    auto ASC = GetAbilitySystemComponent();
    ASC->SetNumericAttributeBase(UPersonaAttributes::GetHealthAttribute(), Health);
    ASC->SetNumericAttributeBase(UPersonaAttributes::GetStaminaAttribute(), Stamina);
    ASC->SetNumericAttributeBase(UPersonaAttributes::GetHungerAttribute(), Hunger);
}
void APersonaCharacter::BecomeOffline()
{
    if (!HasAuthority()) return;
    if(Vehicle && VehicleSeat==0){Vehicle->Input=FPersonaVehicleInput();Vehicle->Handbrake=true;}
    const auto V = GetVitals(); const float H = V->GetHealth(), S = V->GetStamina(), F = V->GetHunger();
    OfflineView = GetBaseAimRotation();
    if (auto PS = GetPlayerState<APersonaPlayerState>()) { SavedTeam = PS->Team; SavedReady = PS->bReady; SavedPlayerName = PS->GetPlayerName(); }
    if (Controller) Controller->UnPossess();
    SetPlayerState(nullptr); InitializeAbilities(); SetVitals(H,S,F);
    bOffline = true; bRestoredBody = false; bSprinting = false; OnRep_Sprinting(); SetOwner(nullptr);
    GetCharacterMovement()->StopMovementImmediately();
    Voice->SetOutputVolume(0); ForceNetUpdate();
}
void APersonaCharacter::ServerSetSprinting_Implementation(bool Enabled)
{
    SetSprintIntent(Enabled);
}
void APersonaCharacter::OnRep_Sprinting() { GetCharacterMovement()->MaxWalkSpeed = WalkSpeed; }
void APersonaCharacter::SetSprintIntent(bool Enabled)
{
    auto Movement=CastChecked<UPersonaMovement>(GetCharacterMovement());
    Movement->bWantsSprint=Enabled;
    bSprinting=Movement->bWantsSprint && Movement->CanSprint();
}
void APersonaCharacter::MoveForward(const FInputActionValue& V) { if (!Vehicle && !CasinoTable && !CasinoCashier && Controller && IsAlive()) AddMovementInput(FRotationMatrix(FRotator(0, Controller->GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::X), V.Get<float>()); }
void APersonaCharacter::MoveRight(const FInputActionValue& V) { if (!Vehicle && !CasinoTable && !CasinoCashier && Controller && IsAlive()) AddMovementInput(FRotationMatrix(FRotator(0, Controller->GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::Y), V.Get<float>()); }
void APersonaCharacter::LookYaw(const FInputActionValue& V) { AddControllerYawInput(V.Get<float>() * MouseSensitivity); }
void APersonaCharacter::LookPitch(const FInputActionValue& V) { AddControllerPitchInput(-V.Get<float>() * MouseSensitivity); }
void APersonaCharacter::SprintStart() { if(!Vehicle && !CasinoTable)SetSprintIntent(true); }
void APersonaCharacter::SprintEnd() { SetSprintIntent(false); }
void APersonaCharacter::CrouchStart() { if(Vehicle || CasinoTable || CasinoCashier || !IsAlive()) return; Crouch(); }
void APersonaCharacter::CrouchEnd() { UnCrouch(); }
void APersonaCharacter::Interact() { if(CasinoTable){if(Interaction->CasinoPanel)Interaction->CasinoPanel->SessionAction(TEXT("leave"));return;}if(Vehicle){ServerVehicleAction(TEXT("exit"));return;}if(bDead && bDryCollapse) ServerWakeAlone(); else Interaction->TryInteract(); }
void APersonaCharacter::ContextJump()
{
    StopJumping();
    if(Vehicle){if(VehicleSeat==0)ServerVehicleAction(TEXT("handbrake"));return;}
    if(CasinoTable || CasinoCashier || bTransit || bLiftDriven || !IsAlive())return;
    Jump();
}
bool APersonaCharacter::StationaryInteraction() const
{return CasinoTable || CasinoCashier || Vehicle || bTransit || bLiftDriven;}
bool APersonaCharacter::CanJumpInternal_Implementation() const
{return !StationaryInteraction() && IsAlive() && Super::CanJumpInternal_Implementation();}
void APersonaCharacter::Jump()
{if(StationaryInteraction()){StopJumping();return;}Super::Jump();}
void APersonaCharacter::Throw() { Interaction->ServerRelease(true); }
void APersonaCharacter::Drop() { Interaction->BeginDrop(); }
void APersonaCharacter::ToggleFieldMap()
{
    auto D=APersonaTrialDirector::Get(GetWorld());
    const auto P=D ? D->Run.Forest.Player(PersistentId) : nullptr;
    bFieldMapOpen=!bFieldMapOpen && IsAlive() && !bTransit && P && P->HasMap && P->Outcome==EForestOutcome::Active;
}
void APersonaCharacter::RecoverFromThirst()
{
    if(!HasAuthority() || !bDryCollapse || !bDead) return;
    const auto Items=Loot->Items;
    const auto D=APersonaTrialDirector::Get(GetWorld());
    const bool InHeist=D && APersonaHeistDirector::IsHeist(D->Run.TrialId) && D->InRun(this) && D->Run.Lift!=EPersonaLiftPhase::Hub;
    ReviveAt(InHeist?GetActorLocation():D?D->HubSpawn:GetActorLocation());
    for(const auto& R:Items) if(auto P=UPersonaLoot::Spawn(GetWorld(),R,GetActorTransform())) Interaction->Store(P);
}
void APersonaCharacter::ServerWakeAlone_Implementation()
{
    if(!bDryCollapse || !bDead) return;
    for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)
        if(*It!=this && !It->bNPC && !It->bOffline && It->IsAlive()) { Interaction->ClientFeedback(TEXT("Вас может поднять напарник")); return; }
    if(auto D=APersonaTrialDirector::Get(GetWorld());D && APersonaHeistDirector::IsHeist(D->Run.TrialId) && D->InRun(this) && D->Run.Lift!=EPersonaLiftPhase::Hub){D->EndHeist(false);return;}
    RecoverFromThirst();
}
void APersonaCharacter::DropEnd() { Interaction->EndDrop(); }
void APersonaCharacter::SlotOne() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(0); }
void APersonaCharacter::SlotTwo() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(1); }
void APersonaCharacter::SlotThree() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(2); }
void APersonaCharacter::SlotFour() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(3); }
void APersonaCharacter::SlotFive() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(4); }
void APersonaCharacter::SlotSix() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(5); }
void APersonaCharacter::SlotSeven() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(6); }
void APersonaCharacter::SlotEight() { if(Vehicle || CasinoTable || CasinoCashier)return; Interaction->CancelActions(); Interaction->ServerSelectSlot(7); }
void APersonaCharacter::Fire() { if(Interaction->CasinoPanel && Interaction->CasinoPanel->IsInViewport())return; if(CasinoTable){Interaction->TryInteract();return;} if(Vehicle){Interaction->TryInteract();return;} if(Interaction->TryBuild()) return; if(!IsAlive()) { if(auto PC=Cast<APersonaPlayerController>(Controller)) PC->CycleSpectator(); } else if(Interaction->Held && Interaction->Held->Definition && !Interaction->Held->Definition->bShotgun) Interaction->ServerUseRation(Interaction->Held); else Weapon->Fire(); }
void APersonaCharacter::AimStart() { Weapon->SetAim(true); }
void APersonaCharacter::AimEnd() { Weapon->SetAim(false); }
void APersonaCharacter::ReloadStart() { if(Vehicle || CasinoTable || CasinoCashier)return; if(Interaction->Held && Interaction->Held->Definition && Interaction->Held->Definition->AssemblyPart>0) { Interaction->bRotateBuild=true;return; } Weapon->Load(true); }
void APersonaCharacter::ReloadEnd() { Interaction->bRotateBuild=false; Weapon->Load(false); }
void APersonaCharacter::RotateBuild(const FInputActionValue& V) { if(Interaction->bRotateBuild) Interaction->BuildYaw=FMath::UnwindDegrees(Interaction->BuildYaw+FMath::Sign(V.Get<float>())*15.f); }
void APersonaCharacter::Pump() { Weapon->Pump(); }
void APersonaCharacter::Inspect() { Weapon->Inspect(); }
void APersonaCharacter::Safety() { Weapon->Safety(); }
void APersonaCharacter::UnloadStart() { Weapon->Unload(true); }
void APersonaCharacter::UnloadEnd() { Weapon->Unload(false); }
void APersonaCharacter::VoiceStart() { if (auto PC = Cast<APlayerController>(Controller)) PC->StartTalking(); }
void APersonaCharacter::VoiceEnd() { if (auto PC = Cast<APlayerController>(Controller)) PC->StopTalking(); }
void APersonaCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    auto EI = CastChecked<UEnhancedInputComponent>(Input);
    auto PC = Cast<APlayerController>(Controller);
    if (!PC || !PC->GetLocalPlayer()) return;
    auto Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer());
    if (Mapping) Subsystem->RemoveMappingContext(Mapping);
    InputSubsystem = Subsystem;
    Mapping = NewObject<UInputMappingContext>(Subsystem); Actions.Reset();
    auto Action = [&](FName Name, EInputActionValueType Type, FKey Positive, FKey Negative = FKey())
    {
        UInputAction* A = NewObject<UInputAction>(Mapping, Name); A->ValueType = Type; Actions.Add(A);
        Mapping->MapKey(A, Positive);
        if (Negative.IsValid()) Mapping->MapKey(A, Negative).Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
        return A;
    };
    EI->BindAction(Action(TEXT("MoveForward"), EInputActionValueType::Axis1D, EKeys::W, EKeys::S), ETriggerEvent::Triggered, this, &ThisClass::MoveForward);
    EI->BindAction(Action(TEXT("MoveRight"), EInputActionValueType::Axis1D, EKeys::D, EKeys::A), ETriggerEvent::Triggered, this, &ThisClass::MoveRight);
    EI->BindAction(Action(TEXT("Yaw"), EInputActionValueType::Axis1D, EKeys::MouseX), ETriggerEvent::Triggered, this, &ThisClass::LookYaw);
    EI->BindAction(Action(TEXT("Pitch"), EInputActionValueType::Axis1D, EKeys::MouseY), ETriggerEvent::Triggered, this, &ThisClass::LookPitch);
    auto JumpAction = Action(TEXT("Jump"), EInputActionValueType::Boolean, EKeys::SpaceBar);
    EI->BindAction(JumpAction, ETriggerEvent::Started, this, &ThisClass::ContextJump);
    EI->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
    auto Sprint = Action(TEXT("Sprint"), EInputActionValueType::Boolean, EKeys::LeftShift);
    EI->BindAction(Sprint, ETriggerEvent::Started, this, &ThisClass::SprintStart); EI->BindAction(Sprint, ETriggerEvent::Completed, this, &ThisClass::SprintEnd);
    auto CrouchAction = Action(TEXT("Crouch"), EInputActionValueType::Boolean, EKeys::LeftControl);
    EI->BindAction(CrouchAction, ETriggerEvent::Started, this, &ThisClass::CrouchStart); EI->BindAction(CrouchAction, ETriggerEvent::Completed, this, &ThisClass::CrouchEnd);
    EI->BindAction(Action(TEXT("Interact"), EInputActionValueType::Boolean, EKeys::E), ETriggerEvent::Started, this, &ThisClass::Interact);
    auto GearMouseAction=Action(TEXT("GearMouse"),EInputActionValueType::Boolean,EKeys::Q);EI->BindAction(GearMouseAction,ETriggerEvent::Started,this,&ThisClass::GearMouseStart);EI->BindAction(GearMouseAction,ETriggerEvent::Completed,this,&ThisClass::GearMouseEnd);
    auto DropAction=Action(TEXT("Drop"),EInputActionValueType::Boolean,EKeys::G);
    EI->BindAction(DropAction,ETriggerEvent::Started,this,&ThisClass::Drop); EI->BindAction(DropAction,ETriggerEvent::Completed,this,&ThisClass::DropEnd);
    EI->BindAction(Action(TEXT("FieldMap"), EInputActionValueType::Boolean, EKeys::M), ETriggerEvent::Started, this, &ThisClass::ToggleFieldMap);
    EI->BindAction(Action(TEXT("Fire"),EInputActionValueType::Boolean,EKeys::LeftMouseButton),ETriggerEvent::Started,this,&ThisClass::Fire);
    auto AimAction=Action(TEXT("Aim"),EInputActionValueType::Boolean,EKeys::RightMouseButton);
    EI->BindAction(AimAction,ETriggerEvent::Started,this,&ThisClass::AimStart); EI->BindAction(AimAction,ETriggerEvent::Completed,this,&ThisClass::AimEnd);
    EI->BindAction(Action(TEXT("BuildRotate"),EInputActionValueType::Axis1D,EKeys::MouseWheelAxis),ETriggerEvent::Triggered,this,&ThisClass::RotateBuild);
    auto Reload=Action(TEXT("Reload"),EInputActionValueType::Boolean,EKeys::R);
    EI->BindAction(Reload,ETriggerEvent::Started,this,&ThisClass::ReloadStart); EI->BindAction(Reload,ETriggerEvent::Completed,this,&ThisClass::ReloadEnd);
    EI->BindAction(Action(TEXT("Pump"),EInputActionValueType::Boolean,EKeys::F),ETriggerEvent::Started,this,&ThisClass::Pump);
    EI->BindAction(Action(TEXT("Inspect"),EInputActionValueType::Boolean,EKeys::T),ETriggerEvent::Started,this,&ThisClass::Inspect);
    EI->BindAction(Action(TEXT("Safety"),EInputActionValueType::Boolean,EKeys::B),ETriggerEvent::Started,this,&ThisClass::Safety);
    auto UnloadAction=Action(TEXT("Unload"),EInputActionValueType::Boolean,EKeys::U);
    EI->BindAction(UnloadAction,ETriggerEvent::Started,this,&ThisClass::UnloadStart); EI->BindAction(UnloadAction,ETriggerEvent::Completed,this,&ThisClass::UnloadEnd);
    EI->BindAction(Action(TEXT("SlotOne"), EInputActionValueType::Boolean, EKeys::One), ETriggerEvent::Started, this, &ThisClass::SlotOne);
    EI->BindAction(Action(TEXT("SlotTwo"), EInputActionValueType::Boolean, EKeys::Two), ETriggerEvent::Started, this, &ThisClass::SlotTwo);
    EI->BindAction(Action(TEXT("SlotThree"), EInputActionValueType::Boolean, EKeys::Three), ETriggerEvent::Started, this, &ThisClass::SlotThree);
    EI->BindAction(Action(TEXT("SlotFour"), EInputActionValueType::Boolean, EKeys::Four), ETriggerEvent::Started, this, &ThisClass::SlotFour);
    EI->BindAction(Action(TEXT("SlotFive"), EInputActionValueType::Boolean, EKeys::Five), ETriggerEvent::Started, this, &ThisClass::SlotFive);
    EI->BindAction(Action(TEXT("SlotSix"), EInputActionValueType::Boolean, EKeys::Six), ETriggerEvent::Started, this, &ThisClass::SlotSix);
    EI->BindAction(Action(TEXT("SlotSeven"), EInputActionValueType::Boolean, EKeys::Seven), ETriggerEvent::Started, this, &ThisClass::SlotSeven);
    EI->BindAction(Action(TEXT("SlotEight"), EInputActionValueType::Boolean, EKeys::Eight), ETriggerEvent::Started, this, &ThisClass::SlotEight);
    auto Talk = Action(TEXT("Talk"), EInputActionValueType::Boolean, EKeys::V);
    EI->BindAction(Talk, ETriggerEvent::Started, this, &ThisClass::VoiceStart); EI->BindAction(Talk, ETriggerEvent::Completed, this, &ThisClass::VoiceEnd);
    Subsystem->AddMappingContext(Mapping, 0);
}
void APersonaCharacter::SetMaxHealth(float Value)
{ GetAbilitySystemComponent()->SetNumericAttributeBase(UPersonaAttributes::GetMaxHealthAttribute(),FMath::Max(1.f,Value)); }
FText APersonaCharacter::InteractionLabel_Implementation() const { return PersistentId.Contains(TEXT("_heist_Employee")) && IsAlive()?FText::FromString(TEXT("E — поговорить / потребовать открыть хранилище")):bDead ? FText::FromString(bDryCollapse ? TEXT("E — помочь напарнику") : TEXT("E — осмотреть тело")) : FText::GetEmpty(); }
void APersonaCharacter::Interact_Implementation(APersonaCharacter* C) { if(HasAuthority() && ActorHasTag(TEXT("HeistEmployee")) && IsAlive()){if(auto H=APersonaHeistDirector::Get(GetWorld()))H->Employee(C,this);return;} if(HasAuthority() && bDead && C && C->IsAlive()) { if(bDryCollapse) RecoverFromThirst(); else C->Interaction->ClientOpenLoot(this); } }
void APersonaCharacter::OnRep_Dead()
{
    for(auto Box:HitVolumes) if(Box) Box->SetCollisionEnabled(bDead ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
    if(!bDead)
    {
        bDeathInitialized=false; CorpseFrames.Reset(); LastCorpseSequence=0;
        SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
        GetCharacterMovement()->StopMovementImmediately(); GetCharacterMovement()->bForceNextFloorCheck=true;
        CorpsePose.Reset(); CorpseFrame=FPersonaCorpseFrame(); CorpseRestAnchors.Reset();
        HitAge=DeathAge=CorpseStableTime=CorpseSendTime=0;
        GetMesh()->SetAllBodiesPhysicsBlendWeight(0);
        DisplayCorpsePose.Reset(); bRagdollStarted=false; PhysicalAnimation->SetStrengthMultiplyer(1);
        GetCharacterMovement()->NetworkSmoothingMode=GetClass()->GetDefaultObject<APersonaCharacter>()->GetCharacterMovement()->NetworkSmoothingMode;
        GetMesh()->SetSimulatePhysics(false); GetMesh()->SetAllBodiesSimulatePhysics(false);
        GetMesh()->AttachToComponent(GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);
        ResetLivingMesh();
        GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly); GetMesh()->SetCollisionResponseToAllChannels(ECR_Ignore);
        GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);
        GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        if(!HitVolumes.IsEmpty()) GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Ignore);
        OnRep_Transit(); return;
    }
    if(bDeathInitialized) { if(!CorpsePose.IsEmpty()) OnRep_Corpse(); return; }
    bDeathInitialized=true;
    if(HasAuthority() || IsLocallyControlled()) Weapon->Cancel(); Interaction->bCharging=false; bSprinting=false;
    CancelMeleeAttack(); DamageFlash=DamageKick=0; LegImpairedUntil=0; HitAge=0;
    Traversal.Active=false; PhysicalAnimation->SetStrengthMultiplyer(0);
    GetMesh()->SetAllMotorsAngularPositionDrive(false,false);
    GetMesh()->SetAllMotorsAngularVelocityDrive(false,false);
    if(IsLocallyControlled() && Interaction->LootTarget) Interaction->CloseLoot();
    GetCharacterMovement()->StopMovementImmediately(); GetCharacterMovement()->DisableMovement();
    GetCharacterMovement()->NetworkSmoothingMode=ENetworkSmoothingMode::Disabled;
    // Character network smoothing owns the attached mesh's visual offset.
    // Dead bodies use authoritative world transforms instead, including on
    // clients that never enabled physics (which normally detaches the mesh).
    GetMesh()->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
    if(auto AI=Cast<APersonaAIController>(Controller)) { AI->StopMovement(); if(AI->BrainComponent) AI->BrainComponent->StopLogic(TEXT("Dead")); }
    FirstPersonArms->SetVisibility(false); GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    GetMesh()->SetCollisionProfileName(TEXT("Ragdoll")); GetMesh()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
    GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel2,ECR_Ignore);
    GetMesh()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block); GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);
    DeathAge=CorpseStableTime=CorpseSendTime=0;
    if(HasAuthority() && DeathState.BlendDelay<=0 && CorpsePose.IsEmpty()) BeginRagdoll();
    else if(!HasAuthority()) { GetMesh()->SetSimulatePhysics(false); GetMesh()->SetAllBodiesSimulatePhysics(false); }
    if(!CorpsePose.IsEmpty()) OnRep_Corpse();
    else if(!HasAuthority() && !CorpseFrame.Pose.IsEmpty()) OnRep_CorpseFrame();
}
void APersonaCharacter::ResetLivingMesh()
{
    const auto Defaults=GetClass()->GetDefaultObject<APersonaCharacter>();
    FTransform Relative=Defaults->GetMesh()->GetRelativeTransform();
    if(bIsCrouched) Relative.AddToTranslation(FVector(0,0,Defaults->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()-GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));
    GetMesh()->SetRelativeTransform(Relative);
    CacheInitialMeshOffset(Relative.GetLocation(),Relative.Rotator());
    auto Move=GetCharacterMovement();
    if(Move->HasPredictionData_Client())
    {
        auto Data=Move->GetPredictionData_Client_Character();
        Data->MeshTranslationOffset=Data->OriginalMeshTranslationOffset=FVector::ZeroVector;
        Data->MeshRotationOffset=Data->OriginalMeshRotationOffset=Data->MeshRotationTarget=Move->NetworkSmoothingMode==ENetworkSmoothingMode::Linear ? GetActorQuat() : FQuat::Identity;
        // Keep CurrentTimeStamp monotonic: resetting the prediction object makes
        // the server reject the owner's moves until the old timestamp is reached.
        Data->SavedMoves.Reset(); Data->PendingMove.Reset(); Data->LastAckedMove.Reset(); Data->bUpdatePosition=false;
    }
    Move->bNetworkSmoothingComplete=true;
}
void APersonaCharacter::OnRep_ReplicatedMovement()
{
    if(bLiftDriven || Vehicle || CasinoTable)return;
    Super::OnRep_ReplicatedMovement();
}
void APersonaCharacter::OnRep_ReplicatedBasedMovement()
{
    if(bLiftDriven || Vehicle || CasinoTable)return;
    Super::OnRep_ReplicatedBasedMovement();
}
void APersonaCharacter::ApplyLiftPosition(const FVector& Position,bool Moving)
{
    bLiftDriven=false;
    SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
    if(bTransit!=Moving || bTransitApplied!=Moving) { bTransit=Moving; OnRep_Transit(); }
    SetActorLocation(Position,false,nullptr,ETeleportType::TeleportPhysics);
}
void APersonaCharacter::OnRep_Transit()
{
    auto Move=GetCharacterMovement();
    CastChecked<UPersonaMovement>(Move)->SetExternalFrame(StationaryInteraction());
    if((bLiftDriven || bTransit) && IsAlive()){Move->StopMovementImmediately();Move->DisableMovement();GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);return;}
    if((Vehicle || CasinoTable || CasinoCashier) && IsAlive()){Move->DisableMovement();GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);return;}
    if(bTransitApplied!=bTransit)
    {
        bTransitApplied=bTransit;
        Move->SetComponentTickEnabled(true);
        Move->bStayBasedInAir=bTransit;
        Move->StayBasedInAirHeight=240;
    }
    if(bSpectator || bDead) { Move->StopMovementImmediately(); Move->DisableMovement(); }
    else if(Move->MovementMode==MOVE_None) Move->SetMovementMode(MOVE_Walking);
    if(bSpectator) { GetMesh()->SetVisibility(false); GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
    else { GetMesh()->SetVisibility(true); if(!bDead) GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); }
}
void APersonaCharacter::HitReaction_Implementation(FName Bone,FVector_NetQuantizeNormal Direction,float Strength)
{
    if(bDead || Vehicle || CasinoTable) return;
    // Living NPCs stay kinematic: an additive pose reacts to damage without
    // moving simulated limbs away from the authoritative movement capsule.
    if(bNPC) return;
    if(!bDead)
    {
        FPhysicalAnimationData Data; Data.OrientationStrength=1200; Data.AngularVelocityStrength=120; Data.PositionStrength=600; Data.VelocityStrength=60;
        PhysicalAnimation->SetStrengthMultiplyer(1);
        FName Root=TEXT("spine_01");
        switch(PersonaBodyRegion(Bone))
        {
        case EPersonaBodyRegion::Head: Root=TEXT("head"); break;
        case EPersonaBodyRegion::LeftArm: Root=TEXT("upperarm_l"); break;
        case EPersonaBodyRegion::RightArm: Root=TEXT("upperarm_r"); break;
        case EPersonaBodyRegion::LeftLeg: Root=TEXT("thigh_l"); break;
        case EPersonaBodyRegion::RightLeg: Root=TEXT("thigh_r"); break;
        default: break;
        }
        PhysicalAnimation->ApplyPhysicalAnimationSettingsBelow(Root,Data,true);
        GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        GetMesh()->SetAllBodiesBelowSimulatePhysics(Root,true,true); HitAge=.35f;
        GetMesh()->SetAllBodiesPhysicsBlendWeight(.45f);
    }
    GetMesh()->AddImpulse(Direction*FMath::Min(Strength*5.f,900.f),Bone,false);
}
void APersonaCharacter::FreezeCorpse()
{
    if(!HasAuthority() || !bDead || !CorpsePose.IsEmpty()) return;
    CorpseMeshTransform=GetMesh()->GetComponentTransform(); CorpsePose=CaptureCorpsePose();
    CorpseFrame.Mesh=CorpseMeshTransform; CorpseFrame.Pose=CorpsePose; CorpseFrame.ServerTime=ServerTime();
    CorpseFrame.Generation=DeathState.Generation; ++CorpseFrame.Sequence; CorpseFrame.Final=true;
    const FVector BodyPosition=GetMesh()->GetBoneLocation(TEXT("pelvis"));
    SetActorLocation(BodyPosition); OnRep_Corpse(); ForceNetUpdate();
}
void APersonaCharacter::OnRep_Corpse()
{
    if(!bDead || CorpsePose.IsEmpty()) return;
    bRagdollStarted=false; DisplayCorpsePose.Reset();
    GetMesh()->SetSimulatePhysics(false); GetMesh()->SetAllBodiesSimulatePhysics(false);
    GetMesh()->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
    GetMesh()->SetWorldTransform(CorpseMeshTransform); GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
}
void APersonaCharacter::ReviveAt(const FVector& Location)
{
    DamageFlash=DamageKick=LandingOffset=0; LegImpairedUntil=ImpairmentImmuneUntil=0; Reaction=FPersonaReactionState(); CancelMeleeAttack();
    CameraHeight=68; SetSprintIntent(false); SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
    GetCharacterMovement()->bWantsToCrouch=false;
    GetCharacterMovement()->UnCrouch(false);
    bDryCollapse=false; Water=100; ThirstStep=0; bDead=bSpectator=bTransit=bLiftDriven=false; CorpsePose.Reset(); CorpseFrame=FPersonaCorpseFrame(); DisplayCorpsePose.Reset(); bRagdollStarted=false; PhysicalAnimation->SetStrengthMultiplyer(1); Loot->Items.Reset(); DeathAge=0;
    GetMesh()->SetSimulatePhysics(false); GetMesh()->SetAllBodiesSimulatePhysics(false);
    GetMesh()->AttachToComponent(GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);
    GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-90),FRotator(0,-90,0));
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    OnRep_Dead(); SetActorLocation(Location,false,nullptr,ETeleportType::TeleportPhysics); SetMaxHealth(100); SetVitals(100,100,100);
    ClientReviveAt(Location); ForceNetUpdate();
}
void APersonaCharacter::ClientReviveAt_Implementation(FVector Location)
{
    if(HasAuthority()) return;
    bDead=bSpectator=bTransit=bLiftDriven=false;
    auto PC=Cast<APlayerController>(Controller);
    SetSprintIntent(PC && PC->IsInputKeyDown(EKeys::LeftShift)); CameraHeight=68;
    auto Move=GetCharacterMovement(); Move->bWantsToCrouch=false; Move->UnCrouch(false);
    OnRep_Dead(); SetActorLocation(Location,false,nullptr,ETeleportType::TeleportPhysics);
    Move->bForceNextFloorCheck=true;
}
void UPersonaAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
    Super::NativeUpdateAnimation(DeltaSeconds);
    if (auto C = Cast<APersonaCharacter>(TryGetPawnOwner()))
    {
        Speed = C->GetVelocity().Size2D(); bFalling = C->GetCharacterMovement()->IsFalling(); bCrouched = C->bIsCrouched;
        const FVector Local = C->GetActorRotation().UnrotateVector(C->GetVelocity());
        Direction = FMath::RadiansToDegrees(FMath::Atan2(Local.Y, Local.X));
        AimPitch = FRotator::NormalizeAxis(C->GetBaseAimRotation().Pitch);
    }
}

bool APersonaCharacter::InGuardTerritory(const FVector& Point) const
{
    if(!bGuardTerritory)return true;
    const FVector P=Point-GuardCenter;return FMath::Abs(P.X)<=GuardExtent.X && FMath::Abs(P.Y)<=GuardExtent.Y && FMath::Abs(P.Z)<=GuardExtent.Z;
}
bool APersonaCharacter::IsGuardAlly(const APersonaCharacter* Other) const
{return Other && bNPC && Other->bNPC && !GuardFaction.IsEmpty() && GuardFaction==Other->GuardFaction;}

void APersonaCharacter::SetLiftFrame(USceneComponent* Frame,const FTransform& Relative,bool Active)
{
    if(Vehicle)return;
    if(Active && Frame)
    {
        if(!bLiftDriven || GetRootComponent()->GetAttachParent()!=Frame)
        {
            SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
            AttachToComponent(Frame,FAttachmentTransformRules::KeepWorldTransform);
            SetActorRelativeTransform(Relative,false,nullptr,ETeleportType::TeleportPhysics);
        }
        bLiftDriven=true;OnRep_Transit();
    }
    else if(bLiftDriven)
    {
        DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);bLiftDriven=false;
        FHitResult Floor;FCollisionQueryParams Q(SCENE_QUERY_STAT(LiftPassengerFloor),false,this);
        for(auto P:Interaction->Slots)if(P)Q.AddIgnoredActor(P);
        const FVector At=GetActorLocation();
        if(GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,30),At-FVector(0,0,220),ECC_Visibility,Q) && Floor.ImpactNormal.Z>.6f)
            SetActorLocation(Floor.ImpactPoint+FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2),false,nullptr,ETeleportType::TeleportPhysics);
        OnRep_Transit();if(HasAuthority())ForceNetUpdate();
    }
}
