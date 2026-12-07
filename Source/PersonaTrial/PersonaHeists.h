#pragma once
#include "CoreMinimal.h"
#include "PersonaInteraction.h"
#include "PersonaHeistState.h"
#include "PersonaHeists.generated.h"

UCLASS()
class PERSONATRIAL_API APersonaHeistPoint : public AActor,public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaHeistPoint();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    UPROPERTY(EditAnywhere) FName PointRole;
    UPROPERTY(EditAnywhere) FName Scenario;
    UPROPERTY(EditAnywhere) int32 Index=0;
    UPROPERTY(EditAnywhere) FVector TrainLocal=FVector::ZeroVector;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Lid;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UTextRenderComponent> Label;
    UPROPERTY(Replicated) bool Open=false;
    FTransform Initial;
};
UCLASS()
class PERSONATRIAL_API APersonaHeistDirector : public AActor
{
    GENERATED_BODY()
    friend class APersonaPlayerController;
public:
    APersonaHeistDirector();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static APersonaHeistDirector* Get(UWorld* World);
    static bool IsHeist(FName Id) { return Id==TEXT("Bank") || Id==TEXT("TrainHeist"); }
    FPersonaHeistRecord State;
    bool bAdminFreezeClock=false;
    UPROPERTY(Replicated) uint8 Recon=0;
    UPROPERTY(Replicated) bool Vault=false;
    UPROPERTY(Replicated) bool Breached=false;
    UPROPERTY(Replicated) bool Cordon=false;
    UPROPERTY(Replicated) bool Police=false;
    UPROPERTY(Replicated) float TrainX=-65000;
    UPROPERTY(Replicated) FString Status;
    void Start();
    void Finish(bool Success);
    void Alarm(APersonaCharacter* Instigator);
    void Interact(APersonaCharacter* C,APersonaHeistPoint* Point);
    void Employee(APersonaCharacter* C,APersonaCharacter* Staff);
    bool BeforeLift(APersonaCharacter* C,bool Up);
    void LiftStart(bool Up,const FTransform& Platform);
    void LiftTick(const FTransform& Platform);
    void LiftFinish(bool Up);
    void Capture();
    void Restore();
    void Abort(APersonaCharacter* C);
    void FreezeRestoredVehicles(bool Frozen);
    TArray<APersonaHeistPoint*> Points(FName PointRole) const;
private:
    float Step=0;
    double LastCoercion=0;
    void SpawnNPCs();
    void SpawnPolice();
    void UpdateBank(float Delta);
    void UpdateTrain(float Delta);
    void GrantCash();
    void GrantDynamite();
};
