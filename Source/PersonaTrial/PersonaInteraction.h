#pragma once
#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Components/ActorComponent.h"
#include "GameFramework/Actor.h"
#include "Engine/DataAsset.h"
#include "PersonaItemState.h"
#include "PersonaInteraction.generated.h"
class APersonaCharacter;
class APersonaProp;
UENUM(BlueprintType)
enum class EPersonaUseKind : uint8 { None, Food, Water, Health };
UCLASS(BlueprintType)
class PERSONATRIAL_API UPersonaItemDefinition : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FText DisplayName;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<class UTexture2D> Icon;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) EPersonaUseKind UseKind=EPersonaUseKind::None;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float UseAmount=0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TSoftObjectPtr<UPersonaItemDefinition> Ammunition;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, meta=(ClampMin="0",ClampMax="1")) float NPCDropChance=0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 NPCDropMin=1;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 NPCDropMax=1;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, meta=(ClampMin="1")) int32 MaxStack = 1;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMesh> Mesh;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector CarryOffset = FVector(55, 14, -30);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FRotator CarryRotation = FRotator::ZeroRotator;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector LeftGrip = FVector(0,-10,0);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector RightGrip = FVector(0,10,0);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bShotgun = false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bStoveCookware = false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 AssemblyPart=0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bBanknote=false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bDynamite=false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bCasinoChip=false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<FName> CatalogTags;
    UPROPERTY(EditAnywhere) TObjectPtr<class UMaterialInterface> PlacementMaterial;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMesh> PumpMesh;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMesh> BoltMesh;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector Muzzle = FVector(49.66,0,7.318);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector AimOffset = FVector(42,0,-7);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aiming") FTransform SightAlignment=FTransform(FRotator::ZeroRotator,FVector(75,0,-13.382));
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") FVector RecoilTranslation=FVector(-12,.4f,2.5f);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") FRotator RecoilRotation=FRotator(12,.7f,-1.2f);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") float CameraRecoilDegrees=8;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") float ResidualRecoilDegrees=4;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") float RecoilAimScale=.75f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") float RecoilYawDegrees=.8f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") float RecoilDuration=.55f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") TObjectPtr<class UCurveFloat> TranslationRecoilCurve;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") TObjectPtr<class UCurveFloat> RotationRecoilCurve;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Recoil") TObjectPtr<class UCurveFloat> CameraRecoilCurve;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Handling") float PumpDuration=.45f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Handling") float LoadDuration=.6f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 Pellets = 24;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float PelletDamage = 24;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float SpreadDegrees = 5.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float Range = 6000;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float FalloffStart = 600;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float FalloffEnd = 2000;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float MinimumDamageScale = .2f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float HeadDamageScale = 2;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float LimbDamageScale = .65f;
};
UINTERFACE(BlueprintType)
class UPersonaInteractable : public UInterface { GENERATED_BODY() };
class PERSONATRIAL_API IPersonaInteractable
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintNativeEvent, BlueprintCallable) FText InteractionLabel() const;
    UFUNCTION(BlueprintNativeEvent, BlueprintCallable) void Interact(APersonaCharacter* Character);
};
UCLASS(ClassGroup=(Persona), meta=(BlueprintSpawnableComponent))
class PERSONATRIAL_API UPersonaInteraction : public UActorComponent
{
    GENERATED_BODY()
public:
    UPersonaInteraction();
    virtual void TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    AActor* TraceTarget() const;
    FHitResult TraceHit() const;
    UFUNCTION(BlueprintCallable) void TryInteract();
    UFUNCTION(Server, Reliable) void ServerInteract(AActor* Target, FName Part = NAME_None);
    UFUNCTION(Server, Reliable) void ServerRelease(bool Throw);
    UFUNCTION(Server, Reliable) void ServerSelectSlot(int32 Slot);
    void BeginDrop();

    UFUNCTION(Server, Reliable) void ServerUseRation(APersonaProp* Expected);
    void UseConsumable(APersonaProp* Expected);
    UPROPERTY(Replicated) bool bCarryingFlag = false;
    // Returns the targeted burner even when occupied; Valid controls placement.
    bool FindCookwarePlacement(FTransform& Transform, bool& Valid) const;
    UFUNCTION(Server, Reliable) void ServerPlaceCookware(APersonaProp* ExpectedItem);
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> PlacementPreview;
    float BuildYaw=0;
    bool bRotateBuild=false;
    bool TryBuild();
    UFUNCTION(Server,Reliable) void ServerBuild(float Yaw);
    UFUNCTION(Server,Reliable) void ServerCasino(const FString& Id,int32 Step,const FString& Action,int32 Value);
    UFUNCTION(Server,Reliable) void ServerTableAction(class APersonaCasinoTable* Table,const FString& Hand,int32 Revision,int64 Request,const FString& Action,int32 Amount=0);
    UFUNCTION(Server,Reliable) void ServerTablePeek(class APersonaCasinoTable* Table,bool Show);
    UFUNCTION(Server,Unreliable) void ServerTableDuelAim(class APersonaCasinoTable* Table,FVector_NetQuantizeNormal Direction);
    UFUNCTION(Server,Reliable) void ServerTableDuelFire(class APersonaCasinoTable* Table,const FString& Hand,int32 Revision,int64 Request,FVector_NetQuantizeNormal Direction);
    UFUNCTION(Server,Reliable) void ServerTableDrop(class APersonaCasinoTable* Table,const FString& Hand,int32 Revision,int64 Request,FName Role,int32 Value,int32 Amount,FVector_NetQuantize Position);
    UFUNCTION(Server,Unreliable) void ServerTableGrip(class APersonaCasinoTable* Table,class APersonaCasinoPiece* Piece,FVector_NetQuantize Position,int32 Amount,int64 Epoch);
    UFUNCTION(Server,Reliable) void ServerCashierDrop(class APersonaCasinoCashier* Cashier,int32 Revision,int64 Request,FName TenderKind,int32 Amount,FVector_NetQuantize Point);
    UFUNCTION(Server,Unreliable) void ServerCashierGrip(class APersonaCasinoCashier* Cashier,class APersonaCasinoPiece* Piece,FVector_NetQuantize Position,int32 Amount,int64 Epoch);
    UFUNCTION(Server,Reliable) void ServerCashierRelease(class APersonaCasinoCashier* Cashier);
    UFUNCTION(Client,Reliable) void ClientCasino(const FString& Id,int32 Step,const FString& Text,const TArray<FString>& Actions);
    UPROPERTY() TObjectPtr<class UPersonaCasinoPanel> CasinoPanel;
    void EndDrop();
    void CancelActions();
    float ThrowAlpha() const;
    UFUNCTION(Server, Reliable) void ServerCharge(bool Begin, bool Cancel = false);
    UFUNCTION(Server, Reliable) void ServerLoot(AActor* Target, int32 Index, bool Deposit, const FString& ExpectedId, FName Part = NAME_None);
    bool CanReachLoot(AActor* Target) const;
    UFUNCTION(Server, Reliable) void ServerCloseLoot(AActor* Target, FName Part = NAME_None);
    UFUNCTION(Client, Reliable) void ClientOpenLoot(AActor* Target, FName Part = NAME_None);
    void CloseLoot();
    UPROPERTY() TObjectPtr<AActor> LootTarget;
    UPROPERTY() FName LootPart;
    TWeakObjectPtr<AActor> ServerLootTarget;
    FName ServerLootPart;
    bool bCharging = false;
    double ChargeStart = 0;
    TWeakObjectPtr<APersonaProp> ChargedItem;
    double ServerChargeStart = -1;
    TWeakObjectPtr<APersonaProp> ServerChargedItem;
    UFUNCTION(Client, Reliable) void ClientFeedback(const FString& Message);
    bool Store(APersonaProp* Item);
    void Remove(APersonaProp* Item);
    void RefreshEquipped();
    void ReleaseAll();
    void ReleaseHeld(bool Throw);
    UPROPERTY(Replicated, BlueprintReadOnly) TObjectPtr<APersonaProp> Held;
    UPROPERTY(Replicated, BlueprintReadOnly) TArray<TObjectPtr<APersonaProp>> Slots;
    UPROPERTY(Replicated, BlueprintReadOnly) int32 SelectedSlot = 0;
    FString Feedback;
    double FeedbackUntil = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float Reach = 280;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Loot", meta=(ClampMin="0")) float CorpseLootReach = 400;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Loot", meta=(ClampMin="0")) float CorpseLootRadius = 45;
};
UCLASS()
class PERSONATRIAL_API APersonaProp : public AActor, public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaProp();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* Character) override;
    void Release(bool Throw);
    bool FindSafePlacement(const FTransform& Desired, const FVector& Origin, FTransform& Result, AActor* Ignore=nullptr) const;
    bool EnsureSafePlacement();
    void GuardPhysicsSweep();
    FTransform PreviousPhysicsTransform;
    bool bPhysicsHistory=false;
    int32 PhysicsSweepCorrections=0;
    UFUNCTION() void OnRep_Holder();
    UFUNCTION() void OnRep_Item();
    int32 StackLimit() const;
    FText ItemName() const;
    FVector Grip(bool Left) const;
    FTransform CarryLocal() const;
    UPROPERTY(EditAnywhere, ReplicatedUsing=OnRep_Item, BlueprintReadOnly) TObjectPtr<UPersonaItemDefinition> Definition;
    UPROPERTY(EditAnywhere, Replicated, BlueprintReadOnly, meta=(ClampMin="1")) int32 Quantity = 1;
    UPROPERTY(ReplicatedUsing=OnRep_Holder, BlueprintReadOnly) bool bStowed = false;
    UPROPERTY(Replicated, BlueprintReadOnly) FPersonaWeaponState WeaponState;
    UPROPERTY(ReplicatedUsing=OnRep_Holder) bool bInTransit = false;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> PumpVisual;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> BoltVisual;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> WorldPump;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> WorldBolt;
    // Stable identity also covers actors spawned by dropping/restoring inventory.
    UPROPERTY(Replicated) FString PersistentItemId;
    UPROPERTY() FString TrialRun;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> OwnerViewMesh;
    // Contact positions in centimetres, relative to the unscaled carry frame.
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grip") FVector LeftGrip = FVector(-13,-24,-1);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grip") FVector RightGrip = FVector(-13,24,-1);
    UPROPERTY(ReplicatedUsing=OnRep_Holder, BlueprintReadOnly) TObjectPtr<APersonaCharacter> Holder;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float ThrowImpulse = 700;
};
UCLASS()
class PERSONATRIAL_API APersonaDoor : public AActor, public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaDoor();
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* Character) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    UFUNCTION() void OnRep_Open();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Hinge;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(ReplicatedUsing=OnRep_Open, BlueprintReadOnly) bool bOpen = false;
};
UCLASS()
class PERSONATRIAL_API APersonaTerminal : public AActor, public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaTerminal();
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* Character) override;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bGoToTrial = true;
};
