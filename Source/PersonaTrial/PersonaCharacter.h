#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "Net/VoiceConfig.h"
#include "Animation/AnimInstance.h"
#include "PersonaInteraction.h"
#include "PersonaCombat.h"
#include "PersonaTraversal.h"
#include "PersonaHeistVehicle.h"
#include "PersonaCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UPersonaInteraction;
class UAbilitySystemComponent;
class UPersonaAttributes;
struct FInputActionValue;

UCLASS()
class PERSONATRIAL_API UPersonaVoiceTalker : public UVOIPTalker
{
    GENERATED_BODY()
public:
    virtual void OnTalkingBegin(UAudioComponent* Audio) override;
    virtual void OnTalkingEnd() override;
    void SetOutputVolume(float Value);
    UPROPERTY(BlueprintReadOnly) bool bTalking = false;
private:
    UPROPERTY() TObjectPtr<UAudioComponent> PlayingAudio;
    float OutputVolume = 1;
};

UCLASS()
class PERSONATRIAL_API APersonaCharacter : public ACharacter, public IAbilitySystemInterface, public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaCharacter(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float Delta) override;
    virtual void OnStartCrouch(float HeightAdjust, float ScaledHeightAdjust) override;
    virtual void OnEndCrouch(float HeightAdjust, float ScaledHeightAdjust) override;
    virtual void Landed(const FHitResult& Hit) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void Jump() override;
    virtual bool CanJumpInternal_Implementation() const override;
    bool StationaryInteraction() const;
    UPROPERTY(ReplicatedUsing=OnRep_Cashier) TObjectPtr<class APersonaCasinoCashier> CasinoCashier;
    UFUNCTION() void OnRep_Cashier();
    UPROPERTY(Replicated) bool CasinoPeeking=false;
    virtual void PossessedBy(AController* NewController) override;
    virtual void OnRep_PlayerState() override;
    virtual void OnRep_ReplicatedMovement() override;
    virtual void OnRep_ReplicatedBasedMovement() override;
    void ApplyLiftPosition(const FVector& Position,bool Moving);
    void SetLiftFrame(USceneComponent* Frame,const FTransform& Relative,bool Active);
    bool IsLiftDriven() const { return bLiftDriven; }
    virtual FRotator GetBaseAimRotation() const override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* Instigator, AActor* Causer) override;
    virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;
    UFUNCTION(BlueprintPure) const UPersonaAttributes* GetVitals() const;
    UFUNCTION(BlueprintPure) bool IsAlive() const;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UCameraComponent> Camera;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USkeletalMeshComponent> FirstPersonArms;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UPersonaInteraction> Interaction;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UPersonaVoiceTalker> Voice;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> VoiceOrigin;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Movement") float WalkSpeed = 600;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Movement") float SprintSpeed = 980;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="View", meta=(ClampMin="0",ClampMax="2")) float CameraMotionIntensity = 1;
    UPROPERTY(EditDefaultsOnly, Category="View") float NormalFOV=100;
    UPROPERTY(EditDefaultsOnly, Category="View") float SprintFOV=105;
    UPROPERTY(EditDefaultsOnly, Category="View") float AimFOV=85;
    UPROPERTY(EditDefaultsOnly, Category="View") float ViewmodelFOV=90;
    UPROPERTY(EditDefaultsOnly, Category="View") float CrouchTransitionTime=.2f;
    void SetSprintIntent(bool Enabled);
    void ContextJump();
    UPROPERTY(ReplicatedUsing=OnRep_Vehicle) TObjectPtr<APersonaHeistVehicle> Vehicle;
    UPROPERTY(ReplicatedUsing=OnRep_Vehicle) int32 VehicleSeat=-1;
    UPROPERTY(ReplicatedUsing=OnRep_CasinoSeat) TObjectPtr<class APersonaCasinoTable> CasinoTable;
    UPROPERTY(Replicated) TObjectPtr<class APersonaCasinoPiece> CasinoGripPiece;
    UPROPERTY(Replicated) FVector_NetQuantize CasinoGripTarget;
    UPROPERTY(Replicated) int32 CasinoGripAmount=0;
    FName CasinoGesture;
    float CasinoGestureUntil=0;
    int64 CasinoGripSequence=0;
    UPROPERTY(ReplicatedUsing=OnRep_CasinoSeat) int32 CasinoSeat=-1;
    UFUNCTION() void OnRep_CasinoSeat();
    UFUNCTION() void OnRep_Vehicle();
    UFUNCTION(Server,Unreliable) void ServerDrive(APersonaHeistVehicle* Car,const FPersonaVehicleInput& Input,int32 Sequence);
    UFUNCTION(Server,Reliable) void ServerVehicleAction(const FString& Action,int32 Value=0);
    void TickVehicle(float Delta);
    float VehicleInputElapsed=0;
    int32 VehicleInputSequence=0;
    float LastVehicleYaw=0;
    bool bGearMouseMode=false;
    bool bGearMouseHeld=false;
    void GearMouseStart();
    void GearMouseEnd();
    float ClutchPedal=0;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="View") float MouseSensitivity = 0.75f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="AI") bool bNPC = false;
    FString GuardFaction;
    bool bGuardTerritory=false;
    FVector GuardCenter=FVector::ZeroVector;
    FVector GuardExtent=FVector::ZeroVector;
    bool InGuardTerritory(const FVector& Point) const;
    bool IsGuardAlly(const APersonaCharacter* Other) const;
    UPROPERTY(ReplicatedUsing=OnRep_Sprinting, BlueprintReadOnly) bool bSprinting = false;
    UFUNCTION(Server, Reliable) void ServerSetSprinting(bool Enabled);
    UFUNCTION() void OnRep_Sprinting();
    void InitializeAbilities();
    // Shared carry frame: the prop and both arm solvers use these same contacts.
    FTransform GetCarryTransform(bool FirstPerson = false) const;
    UPROPERTY(Replicated, BlueprintReadOnly) bool bOffline = false;
    UPROPERTY(Replicated, BlueprintReadOnly) FString PersistentId;
    UPROPERTY(Replicated, BlueprintReadOnly) int32 SavedTeam = 0;
    bool SavedReady = false;
    FString SavedPlayerName;
    void SetVitals(float Health, float Stamina, float Hunger);
    UPROPERTY(Replicated) float Water = 100;
    UPROPERTY(Replicated) bool bDryCollapse = false;
    bool bFieldMapOpen = false;
    // Test controls are session-only; they never enter a character save.
    bool bAdminGod=false;
    bool bAdminFreezeVitals=false;
    UPROPERTY(ReplicatedUsing=OnRep_AdminFly) bool bAdminFly=false;
    UFUNCTION() void OnRep_AdminFly();
    float ThirstStep = 0;
    void RecoverFromThirst();
    UFUNCTION(Server,Reliable) void ServerWakeAlone();
    void BecomeOffline();
    UFUNCTION(Client, Reliable) void ClientResumeMovement(bool Crouched, FVector Velocity);
    float HandMotionTime = 0;
    float HandMoveAlpha = 0;
    float CarryAlpha = 0;
    float HandAirOffset = 0;
    UPROPERTY(Replicated) float CarryDistance = 65;
    UPROPERTY(Replicated) FRotator OfflineView = FRotator::ZeroRotator;
    bool bRestoredBody = false;
    FVector ResumeVelocity = FVector::ZeroVector;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<class UPersonaWeapon> Weapon;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<class UPersonaLoot> Loot;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UPhysicalAnimationComponent> PhysicalAnimation;
    UPROPERTY(ReplicatedUsing=OnRep_Dead, BlueprintReadOnly) bool bDead = false;
    UPROPERTY(ReplicatedUsing=OnRep_Transit, BlueprintReadOnly) bool bSpectator = false;
    UPROPERTY(ReplicatedUsing=OnRep_Transit, BlueprintReadOnly) bool bTransit = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bShowActionHands = false;
    UPROPERTY(Replicated) float DamageScale = 1;
    UPROPERTY(EditDefaultsOnly, Category="Combat") TObjectPtr<UPersonaCombatProfile> CombatProfile;
    const UPersonaCombatProfile* CombatSettings() const;
    UPROPERTY() TArray<TObjectPtr<class UBoxComponent>> HitVolumes;
    void InitializeHitVolumes();
    UPROPERTY(Replicated, BlueprintReadOnly) FPersonaAttackState AttackState;
    UPROPERTY(ReplicatedUsing=OnRep_Reaction, BlueprintReadOnly) FPersonaReactionState Reaction;
    UPROPERTY(Replicated) float LegImpairedUntil=0;
    UPROPERTY(Replicated) float NPCMoveSpeed=300;
    UPROPERTY(Replicated) FPersonaTraversalState Traversal;
    float ImpairmentImmuneUntil=0;
    float LegSpeedScale() const;
    float ServerTime() const;
    void StartMeleeAttack(int32 Variant);
    void CancelMeleeAttack();
    UFUNCTION() void OnRep_Reaction();
    UFUNCTION(Client, Reliable) void ClientDamageFeedback(float Amount, FVector_NetQuantizeNormal Direction);
    float DamageFlash=0;
    FVector DamageDirection=FVector::ZeroVector;
    FRotator ViewSway=FRotator::ZeroRotator;
    UPROPERTY(ReplicatedUsing=OnRep_Corpse) TArray<FTransform> CorpsePose;
    UPROPERTY(ReplicatedUsing=OnRep_Corpse) FTransform CorpseMeshTransform;
    UPROPERTY(Replicated) FPersonaDeathState DeathState;
    UPROPERTY(ReplicatedUsing=OnRep_CorpseFrame) FPersonaCorpseFrame CorpseFrame;
    UFUNCTION() void OnRep_CorpseFrame();
    TArray<FTransform> DisplayCorpsePose;
    TArray<FPersonaBodyMotion> CaptureBodyMotion() const;
    void RestoreBodyMotion(const TArray<FPersonaBodyMotion>& Bodies);
    bool bRagdollStarted=false;
    bool bDeathInitialized=false;
    float RagdollStartPoseError=0, RagdollStartAngleError=0;
    TArray<FPersonaCorpseFrame> CorpseFrames;
    uint32 LastCorpseSequence=0;
    void BeginRagdoll();
    void TickCorpse(float Delta);
    float CorpseRestTime() const { return CorpseStableTime; }
    TArray<FTransform> CaptureCorpsePose() const;
    UFUNCTION() void OnRep_Dead();
    UFUNCTION() void OnRep_Transit();
    UFUNCTION() void OnRep_Corpse();
    UFUNCTION(NetMulticast, Unreliable) void HitReaction(FName Bone, FVector_NetQuantizeNormal Direction, float Strength);
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* Character) override;
    void FreezeCorpse();
    void ReviveAt(const FVector& Location);
    UFUNCTION(Client, Reliable) void ClientReviveAt(FVector Location);
    void SetMaxHealth(float Value);
private:
    bool bLiftDriven=false, bTransitApplied=false;
    void ResetLivingMesh();
    void UpdateView(float Delta);
    void UpdateMelee(float Delta);
    void ReactToDamage(FName Bone, const FVector& Direction, float Damage);
    bool bStrikeApplied=false;
    FVector PreviousStrikePositions[4];
    bool bStrikePositionValid=false;
    float CameraHeight=68, LandingOffset=0, DamageKick=0;
    float PreviousViewYaw=0;
    FVector PreviousViewVelocity=FVector::ZeroVector;
    float DeathAge=0, HitAge=0;
    float CorpseStableTime=0, CorpseSendTime=0;
    TArray<FTransform> CorpseRestAnchors;
    void DropEnd();
    void ToggleFieldMap();
    void Fire();
    void AimStart();
    void AimEnd();
    void RotateBuild(const FInputActionValue& Value);
    void ReloadStart();
    void ReloadEnd();
    void Pump();
    void Inspect();
    void Safety();
    void UnloadStart();
    void UnloadEnd();
    UPROPERTY() TObjectPtr<UAbilitySystemComponent> NPCAbilitySystem;
    UPROPERTY() TObjectPtr<UPersonaAttributes> NPCAttributes;
    UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
    TWeakObjectPtr<class UEnhancedInputLocalPlayerSubsystem> InputSubsystem;
    UPROPERTY() TArray<TObjectPtr<UInputAction>> Actions;
    FTimerHandle VoiceRegistration;
    float FootstepTime = 0;
    float VitalsTime = 0;
    bool bVoiceRegistered = false;
    void RegisterVoice();
    void MoveForward(const FInputActionValue& Value);
    void MoveRight(const FInputActionValue& Value);
    void LookYaw(const FInputActionValue& Value);
    void LookPitch(const FInputActionValue& Value);
    void SprintStart();
    void SprintEnd();
    void CrouchStart();
    void CrouchEnd();
    void Interact();
    void Throw();
    void Drop();
    void SlotOne();
    void SlotTwo();
    void SlotThree();
    void SlotFour();
    void SlotFive();
    void SlotSix();
    void SlotSeven();
    void SlotEight();
    void VoiceStart();
    void VoiceEnd();
};

UCLASS(Transient, Blueprintable)
class PERSONATRIAL_API UPersonaAnimInstance : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual void NativeInitializeAnimation() override;
    virtual void NativeUpdateAnimation(float DeltaSeconds) override;
    virtual void NativePostEvaluateAnimation() override;
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UBlendSpace> Locomotion;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> JumpClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> HandsClip;
    UPROPERTY() TObjectPtr<class UAnimSequence> CasinoIdle;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TArray<TObjectPtr<class UAnimSequence>> AttackClips;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> HitClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> LandClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UBlendSpace> CrouchLocomotion;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> CrouchEnterClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> CrouchExitClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TObjectPtr<class UAnimSequence> ClimbClip;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Animation") TArray<TObjectPtr<class UAnimSequence>> DeathClips;
    UPROPERTY(BlueprintReadOnly) float Speed = 0;
    UPROPERTY(BlueprintReadOnly) float Direction = 0;
    UPROPERTY(BlueprintReadOnly) bool bFalling = false;
    UPROPERTY(BlueprintReadOnly) bool bCrouched = false;
    UPROPERTY(BlueprintReadOnly) float AimPitch = 0;
    bool FootContact[2]={false,false};
    float GaitPhase=0;
};
