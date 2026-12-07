#include "PersonaCombat.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "PersonaAI.h"
#include "PersonaAttributes.h"
#include "PersonaWeapon.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/BoxComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<float> CVarPersonaCameraMotion(TEXT("persona.CameraMotion"),1.f,
    TEXT("Local camera bob, lean and landing intensity. 0 disables cosmetic motion; range 0-2."),ECVF_Default);

float APersonaCharacter::ServerTime() const
{ const auto GS=GetWorld()->GetGameState(); return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds(); }
const UPersonaCombatProfile* APersonaCharacter::CombatSettings() const
{ return CombatProfile ? CombatProfile.Get() : GetDefault<UPersonaCombatProfile>(); }
void APersonaCharacter::InitializeHitVolumes()
{
    if(!bNPC) return;
    for(const auto& Shape:CombatSettings()->HitVolumes)
    {
        if(GetMesh()->GetBoneIndex(Shape.Bone)<0) continue;
        auto Box=NewObject<UBoxComponent>(this);
        Box->SetupAttachment(GetMesh(),Shape.Bone); Box->SetRelativeLocation(Shape.Center);
        Box->SetBoxExtent(Shape.Extent); Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Box->SetCollisionResponseToAllChannels(ECR_Ignore); Box->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Block);
        Box->SetGenerateOverlapEvents(false); Box->SetCanEverAffectNavigation(false);
        Box->RegisterComponent(); HitVolumes.Add(Box);
    }
    if(!HitVolumes.IsEmpty()) GetMesh()->SetCollisionResponseToChannel(ECC_GameTraceChannel1,ECR_Ignore);
}
float APersonaCharacter::LegSpeedScale() const
{ return ServerTime()<LegImpairedUntil ? CombatSettings()->LegSlowScale : 1.f; }
void APersonaCharacter::OnStartCrouch(float Height,float Scaled)
{
    Super::OnStartCrouch(Height,Scaled);
    CameraHeight+=Scaled;
}
void APersonaCharacter::OnEndCrouch(float Height,float Scaled)
{
    Super::OnEndCrouch(Height,Scaled);
    CameraHeight-=Scaled;
}
void APersonaCharacter::Landed(const FHitResult& Hit)
{
    auto Move=GetCharacterMovement();
    const auto HitBase=MovementBaseUtility::GetMovementBaseDataFromHitResult(&Hit);
    const FVector SurfaceVelocity=MovementBaseUtility::GetMovementBaseVelocity(&HitBase,Hit.BoneName)
        +MovementBaseUtility::GetMovementBaseTangentialVelocity(&HitBase,Hit.BoneName,Hit.ImpactPoint);
    FVector WorldVelocity=GetVelocity();
    // StayBasedInAir transports the capsule separately from Velocity. After
    // detaching CMC imparts the base velocity once and Velocity becomes world.
    if(Move->IsFalling() && Move->bStayBasedInAir && GetMovementBaseInterfaceData()->IsValid())
    {
        const auto& Based=GetBasedMovement();
        WorldVelocity+=MovementBaseUtility::GetMovementBaseVelocity(&Based.MovementBaseInterfaceData,Based.BoneName)
            +MovementBaseUtility::GetMovementBaseTangentialVelocity(&Based.MovementBaseInterfaceData,Based.BoneName,GetActorLocation());
    }
    const float ImpactSpeed=FMath::Max(0.f,float(FVector::DotProduct(SurfaceVelocity-WorldVelocity,Hit.ImpactNormal)));
    LandingOffset=-FMath::Clamp(ImpactSpeed*.005f,0.f,3.f);
    Super::Landed(Hit);
    if(HasAuthority() && !bNPC && IsAlive())
    {
        const float Height=FMath::Square(ImpactSpeed)/(2*FMath::Max(1.f,FMath::Abs(GetCharacterMovement()->GetGravityZ())));
        const float Damage=FMath::Clamp((Height-500.f)/1000.f,0.f,1.f)*100.f;
        if(Damage>0)
        {
            bDryCollapse=GetActorLocation().Z>-5000 && GetWorld()->GetMapName().Contains(TEXT("L_Hub"));
            UGameplayStatics::ApplyDamage(this,Damage,nullptr,this,UDamageType::StaticClass());
            if(IsAlive()) bDryCollapse=false;
        }
    }
}
void APersonaCharacter::UpdateView(float Delta)
{
    if(bNPC) return;
    const float TargetHeight=CasinoTable?88.f:Vehicle?71.f:bIsCrouched ? CrouchedEyeHeight : 68.f;
    // Exponential decay remains stable across frame rates and capsule corrections.
    CameraHeight=FMath::Lerp(TargetHeight,CameraHeight,FMath::Exp(-Delta*4.6f/FMath::Max(.05f,CrouchTransitionTime)));
    if(!IsLocallyControlled()) { Camera->SetRelativeLocation(FVector(0,0,CameraHeight)); return; }
    const float Amount=FMath::Clamp(CameraMotionIntensity*CVarPersonaCameraMotion.GetValueOnGameThread(),0.f,2.f);
    const float Aim=Weapon->AimAlpha;
    const float Motion=Amount*(1-.85f*Aim)*(IsAlive() && !bTransit && !Vehicle && !CasinoTable && !CasinoCashier ? 1.f : 0.f);
    const FVector Velocity=GetVelocity();
    const FVector Acceleration=(Velocity-PreviousViewVelocity)/FMath::Max(Delta,.001f);
    const FRotator Control=GetBaseAimRotation();
    const float Turn=FMath::FindDeltaAngleDegrees(PreviousViewYaw,Control.Yaw)/FMath::Max(Delta,.001f);
    const FVector LocalAcceleration=FRotationMatrix(FRotator(0,Control.Yaw,0)).GetTransposed().TransformVector(Acceleration);
    const float Gait=GetCharacterMovement()->IsMovingOnGround() ? HandMoveAlpha : 0.f;
    const float Bob=FMath::Cos(HandMotionTime*2)*Gait*(bSprinting ? 1.1f : .55f);
    LandingOffset*=FMath::Exp(-Delta*12);
    DamageFlash=FMath::Max(0.f,DamageFlash-Delta*2.5f);
    DamageKick*=FMath::Exp(-Delta*13);
    const FRotator SwayTarget(
        FMath::Clamp(-LocalAcceleration.X*.00012f,-.5f,.5f),
        0,
        FMath::Clamp(-Turn*.0014f-LocalAcceleration.Y*.0001f,-.7f,.7f));
    ViewSway=FMath::RInterpTo(ViewSway,SwayTarget,Delta,12);
    Camera->SetRelativeLocation(FVector(Vehicle?5.f:0.f,FMath::Sin(HandMotionTime)*Gait*.3f*Motion,CameraHeight+(Bob+LandingOffset)*Motion));
    FRotator View=Control+ViewSway*Motion;
    View.Pitch+=DamageKick*.8f*Amount;
    Camera->SetWorldRotation(View);
    const float FOV=CasinoTable?94.f:FMath::Lerp(bSprinting ? SprintFOV : NormalFOV,AimFOV,Aim);
    Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView,FOV,Delta,10));
    Camera->SetFirstPersonFieldOfView(ViewmodelFOV);
    PreviousViewVelocity=Velocity; PreviousViewYaw=Control.Yaw;
}
void APersonaCharacter::ClientDamageFeedback_Implementation(float Amount,FVector_NetQuantizeNormal Direction)
{
    if(!IsLocallyControlled() || bDead) return;
    DamageFlash=FMath::Clamp(DamageFlash+Amount/55.f,.25f,1.f);
    DamageKick=FMath::Min(1.2f,DamageKick+Amount/45.f); DamageDirection=Direction;
    if(auto Sound=LoadObject<USoundBase>(nullptr,TEXT("/Game/Persona/Audio/HitBody.HitBody")))
        UGameplayStatics::PlaySound2D(this,Sound,.8f,.85f);
}
void APersonaCharacter::ReactToDamage(FName Bone,const FVector& Direction,float Damage)
{
    Reaction.Sequence++; Reaction.Region=PersonaBodyRegion(Bone); Reaction.Start=ServerTime();
    const auto Profile=CombatSettings();
    const bool Leg=Reaction.Region==EPersonaBodyRegion::LeftLeg || Reaction.Region==EPersonaBodyRegion::RightLeg;
    const bool Arm=Reaction.Region==EPersonaBodyRegion::LeftArm || Reaction.Region==EPersonaBodyRegion::RightArm;
    Reaction.Duration=FMath::Max(.05f,Reaction.Region==EPersonaBodyRegion::Head ? Profile->HeadReactionDuration
        : Leg ? Profile->LegReactionDuration : Arm ? Profile->ArmReactionDuration : Profile->TorsoReactionDuration);
    Reaction.Strength=FMath::Clamp(Damage*Profile->ImpactImpulsePerDamage,0.f,Profile->MaxImpactImpulse); Reaction.Direction=Direction;
    OnRep_Reaction();
    if(bNPC && !bDead && ServerTime()>=ImpairmentImmuneUntil)
    {
        if(Leg) LegImpairedUntil=ServerTime()+CombatSettings()->LegSlowDuration;
        if(Arm || Leg || Reaction.Region==EPersonaBodyRegion::Head) CancelMeleeAttack();
        if(auto AI=Cast<APersonaAIController>(Controller))
        {
            AI->StaggerUntil=GetWorld()->GetTimeSeconds()+(Arm ? Profile->ArmInterruptDuration : Reaction.Duration);
            // Abort the path but retain momentum for CharacterMovement braking.
            const FVector Velocity=GetVelocity(); AI->StopMovement(); GetCharacterMovement()->Velocity=Velocity;
        }
        ImpairmentImmuneUntil=ServerTime()+CombatSettings()->ImpairmentCooldown;
    }
    ForceNetUpdate();
}
void APersonaCharacter::OnRep_Reaction()
{
    if(!Reaction.Sequence || ServerTime()-Reaction.Start>Reaction.Duration+.3f) return;
    static const FName Bones[]={TEXT("spine_02"),TEXT("head"),TEXT("upperarm_l"),TEXT("upperarm_r"),TEXT("thigh_l"),TEXT("thigh_r")};
    HitReaction_Implementation(Bones[static_cast<uint8>(Reaction.Region)],Reaction.Direction,Reaction.Strength);
}
void APersonaCharacter::StartMeleeAttack(int32 Variant)
{
    if(!HasAuthority() || !bNPC || !IsAlive() || AttackState.Playing) return;
    const auto Profile=CombatSettings();
    AttackState.Sequence++; AttackState.Variant=FMath::Clamp(Variant,0,3);
    AttackState.Start=ServerTime(); AttackState.Playing=true;
    AttackState.Windup=Variant==3 ? Profile->HeavyWindup : Profile->NormalWindup;
    AttackState.Active=Profile->ActiveTime; AttackState.Recovery=Profile->RecoveryTime;
    bStrikeApplied=false; bStrikePositionValid=false; ForceNetUpdate();
}
void APersonaCharacter::CancelMeleeAttack()
{
    if(HasAuthority()) { AttackState.Playing=false; bStrikeApplied=true; ForceNetUpdate(); }
}
void APersonaCharacter::UpdateMelee(float Delta)
{
    if(!AttackState.Playing) return;
    if(!IsAlive()) { CancelMeleeAttack(); return; }
    const float Elapsed=ServerTime()-AttackState.Start;
    const float End=AttackState.Windup+AttackState.Active;
    if(Elapsed>=End+AttackState.Recovery) { CancelMeleeAttack(); return; }
    static const FName Limbs[]={TEXT("hand_l"),TEXT("hand_r"),TEXT("foot_l"),TEXT("foot_r")};
    FVector Current[4]; for(int32 I=0;I<4;++I) Current[I]=GetMesh()->GetBoneLocation(Limbs[I]);
    if(!bStrikePositionValid) { for(int32 I=0;I<4;++I) PreviousStrikePositions[I]=Current[I]; bStrikePositionValid=true; }
    if(Elapsed<AttackState.Windup || Elapsed>End || bStrikeApplied)
    { for(int32 I=0;I<4;++I) PreviousStrikePositions[I]=Current[I]; return; }
    const auto Profile=CombatSettings();
    const FVector Start=GetActorLocation()+FVector(0,0,22);
    const FVector Forward=GetActorForwardVector();
    TArray<FHitResult> Hits;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(PersonaMelee),true,this);
    for(int32 I=0;I<4;++I)
    {
        const FName ContactBone=Profile->StrikeBones.IsValidIndex(AttackState.Variant) ? Profile->StrikeBones[AttackState.Variant] : FName(TEXT("hand_r"));
        if(Limbs[I]!=ContactBone) continue;
        TArray<FHitResult> LimbHits;
        GetWorld()->SweepMultiByObjectType(LimbHits,PreviousStrikePositions[I],Current[I],FQuat::Identity,
            FCollisionObjectQueryParams(ECC_GameTraceChannel2),FCollisionShape::MakeSphere(Profile->StrikeRadius),Query);
        Hits.Append(LimbHits); PreviousStrikePositions[I]=Current[I];
    }
    for(const auto& Hit:Hits)
    {
        auto Victim=Cast<APersonaCharacter>(Hit.GetActor());
        if(!Victim || Victim->bNPC || !Victim->IsAlive()) continue;
        if(FVector::Dist2D(GetActorLocation(),Victim->GetActorLocation())>Profile->AttackReach || FMath::Abs(GetActorLocation().Z-Victim->GetActorLocation().Z)>70) continue;
        FHitResult Wall;
        if(GetWorld()->LineTraceSingleByChannel(Wall,Start,Hit.ImpactPoint,ECC_Visibility,Query) && Wall.GetActor()!=Victim) continue;
        bStrikeApplied=true;
        UGameplayStatics::ApplyPointDamage(Victim,(AttackState.Variant==3 ? Profile->HeavyDamage : Profile->NormalDamage)*DamageScale,
            Forward,Hit,Controller,this,UDamageType::StaticClass());
        break;
    }
}
