#pragma once
#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "ChaosVehicleWheel.h"
#include "PersonaInteraction.h"
#include "PersonaHeistState.h"
#include "PersonaHeistVehicle.generated.h"

USTRUCT(BlueprintType)
struct FPersonaVehiclePart
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere) FName Name;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Mesh;
    UPROPERTY(EditAnywhere) FVector Offset=FVector::ZeroVector;
};
UCLASS(BlueprintType)
class PERSONATRIAL_API UPersonaVehicleDefinition : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere) TObjectPtr<USkeletalMesh> Body;
    UPROPERTY(EditAnywhere) TArray<FPersonaVehiclePart> Parts;
    UPROPERTY(EditAnywhere) TMap<FName,FVector> Markers;
};
UCLASS()
class PERSONATRIAL_API UPersonaFrontWheel : public UChaosVehicleWheel
{
    GENERATED_BODY()
public: UPersonaFrontWheel();
};
UCLASS()
class PERSONATRIAL_API UPersonaRearWheel : public UChaosVehicleWheel
{
    GENERATED_BODY()
public: UPersonaRearWheel();
};
USTRUCT()
struct FPersonaVehicleInput
{
    GENERATED_BODY()
    UPROPERTY() float Throttle=0;
    UPROPERTY() float Brake=0;
    UPROPERTY() float Clutch=0;
    UPROPERTY() float Steering=0;
    UPROPERTY() bool Handbrake=false;
    UPROPERTY() bool CabinControls=false;
};
UCLASS()
class PERSONATRIAL_API APersonaHeistVehicle : public AWheeledVehiclePawn,public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaHeistVehicle();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void OnRep_ReplicatedMovement() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    UPROPERTY(Replicated) FString VehicleId;
    UPROPERTY(Replicated) FString TrialRun;
    UPROPERTY(Replicated) bool Owned=false;
    UPROPERTY(Replicated) bool Locked=false;
    UPROPERTY(Replicated) bool Engine=false;
    UPROPERTY(Replicated) bool Handbrake=true;
    UPROPERTY(Replicated) float RPM=0;
    UPROPERTY(Replicated) int32 Gear=0;
    UPROPERTY(Replicated) uint8 Doors=0;
    UPROPERTY(Replicated) bool TrunkOpen=false;
    UPROPERTY(Replicated) TArray<TObjectPtr<APersonaCharacter>> Seats;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UPersonaLoot> Loot;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UAudioComponent> EngineAudio;
    UPROPERTY() TObjectPtr<UPersonaVehicleDefinition> Definition;
    UPROPERTY() TMap<FName,TObjectPtr<UStaticMeshComponent>> Visuals;
    UPROPERTY(Replicated) FPersonaVehicleInput Input;
    UPROPERTY(Replicated) TArray<float> WheelOffsets;
    UPROPERTY(Replicated) bool LiftMounted=false;
    UPROPERTY(Replicated) FTransform LiftRelative;
    bool Restoring=false;
    FPersonaVehicleRecord PendingRestore;
    float CoastingRPM=0;
    double LastInput=0;
    int32 LastInputSequence=-1;
    TWeakObjectPtr<AController> InputController;
    int32 HackPhase=0,HackStep=0;
    int32 PanelRevision=0;
    FString HackOwner;
    TArray<int32> HackSequence;
    float HackTurn=0,HackStrain=0;
    double HackInputAt=0;
    void Configure();
    void Enter(APersonaCharacter* C,int32 Seat);
    void Exit(APersonaCharacter* C,bool Force=false);
    void ReceiveInput(APersonaCharacter* C,const FPersonaVehicleInput& Value,int32 Sequence);
    void Action(APersonaCharacter* C,const FString& Action,int32 Value=0);
    void Panel(APersonaCharacter* C);
    void PanelAction(APersonaCharacter* C,int32 Step,const FString& Action,int32 Value);
    FVector Marker(FName Name) const;
    void Capture(FPersonaVehicleRecord& R) const;
    void Restore(const FPersonaVehicleRecord& R);
    void SetLift(bool Mount,const FTransform& Platform=FTransform::Identity);
    static APersonaHeistVehicle* Find(UWorld* World,const FString& Id);
private:
    float VisualWheelAngle=0;
    FVector LastVisualPosition=FVector::ZeroVector;
    bool HasVisualPosition=false;
    float PhysicsStep=0;
    float StallAge=0;
    bool HasNetTarget=false;
    float NetAge=0;
    FTransform NetTarget;
    FVector NetVelocity=FVector::ZeroVector;
    void SimulateDrivetrain(float Delta);
};
