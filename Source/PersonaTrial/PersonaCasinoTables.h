#pragma once
#include "CoreMinimal.h"
#include "PersonaInteraction.h"
#include "PersonaCasinoState.h"
#include "PersonaCasinoTables.generated.h"

UCLASS(BlueprintType)
class UPersonaCasinoAssets : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere) float DiceRollSeconds=3;
    UPROPERTY(EditAnywhere) float DiceDealerRollSeconds=4;
    UPROPERTY(EditAnywhere) float DuelPickupSeconds=1.1f;
    UPROPERTY(EditAnywhere) float DuelHoldSeconds=1.8f;
    UPROPERTY(EditAnywhere) float DuelFireSeconds=.65f;
    UPROPERTY(EditAnywhere) float DuelReturnSeconds=1;
    UPROPERTY(EditAnywhere) FVector DuelGunGrip=FVector(0,4.5f,2.5f);
    UPROPERTY(EditAnywhere) FVector DuelGunMuzzle=FVector(0,-15.5f,7.3f);
    UPROPERTY(EditAnywhere) FVector PublicInspection=FVector(70,0,21);
    UPROPERTY(EditAnywhere) FVector DiceInspection=FVector(70,0,12);
    UPROPERTY(EditAnywhere) TArray<TObjectPtr<UStaticMesh>> Cards;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Back;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Chip;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Die;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Wheel;
    UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> NPCChair;
    UPROPERTY(EditAnywhere) TMap<FName,TObjectPtr<class UAnimSequence>> Animations;
    UPROPERTY(EditAnywhere) TMap<FName,TObjectPtr<class USoundBase>> Sounds;
    UPROPERTY(EditAnywhere) TMap<FName,TObjectPtr<UStaticMesh>> Props;
};
UCLASS()
class APersonaCasinoPiece : public AActor,public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaCasinoPiece();
    virtual void Tick(float Delta) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    UPROPERTY(Replicated) TObjectPtr<class APersonaCasinoTable> Table;
    UPROPERTY(Replicated) TObjectPtr<class APersonaCasinoCashier> Cashier;
    UPROPERTY(Replicated) FName PieceRole;
    UPROPERTY(Replicated) int32 Seat=-1;
    UPROPERTY(Replicated) int32 Value=0;
    UPROPERTY(Replicated) int32 PublicFace=-1;
    UPROPERTY(Replicated) FString OwnerId;
    UPROPERTY(Replicated) int32 PrivateFace=-1; // COND_OwnerOnly
    UPROPERTY(Replicated) FVector Start=FVector::ZeroVector;
    UPROPERTY(Replicated) float Started=0;
    UPROPERTY(Replicated) int32 Amount=0;
    UPROPERTY() TArray<TObjectPtr<class UInstancedStaticMeshComponent>> Stacks;
    bool LocalDragging=false,Peeked=false,LocalHover=false;
    float PeekAlpha=0;
    float HeardCardAt=-1;
    int32 HeardAmount=-1;
    FVector LocalDrag=FVector::ZeroVector;
    int32 LocalAmount=0,CachedAmount=-1,CachedPreview=-1;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UTextRenderComponent> Label;
};
UCLASS()
class PERSONATRIAL_API APersonaCasinoTable : public AActor,public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaCasinoTable();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    static APersonaCasinoTable* Get(UWorld* W,int32 Index);
    static UPersonaCasinoAssets* Assets();
    UPROPERTY(EditAnywhere,Replicated) int32 TableIndex=0;
    UPROPERTY(EditAnywhere,Replicated) FName Kind=TEXT("Cards");
    UPROPERTY(EditAnywhere,Replicated) TArray<FVector> Seats;
    UPROPERTY(EditAnywhere) TArray<FVector> Exits;
    UPROPERTY(Replicated) TArray<FPersonaCasinoVisibleSeat> VisiblePlayers;
    UPROPERTY(Replicated) FString RoundId;
    UPROPERTY(Replicated) FName Game=TEXT("draw");
    UPROPERTY(Replicated) int32 Phase=0;
    UPROPERTY(Replicated) int32 Revision=0;
    UPROPERTY(Replicated) int32 TurnSeat=-1;
    UPROPERTY(Replicated) int32 Pot=0;
    UPROPERTY(Replicated) float Deadline=0;
    UPROPERTY(Replicated) FString Message;
    UPROPERTY(Replicated) FName Animation=TEXT("Idle");
    UPROPERTY(Replicated) int32 AnimationRevision=0;
    UPROPERTY(Replicated) int32 WheelResult=-1;
    UPROPERTY(Replicated) bool SoloOpponent=false;
    UPROPERTY(Replicated) int32 DuelSoundRevision=0;
    UPROPERTY(Replicated) float DiceRollEnd=0;
    UPROPERTY(Replicated) FString DiceOwner;
    UPROPERTY(Replicated) int32 DuelStage=0;
    UPROPERTY(Replicated) float DuelStageEnd=0;
    UPROPERTY(Replicated) FString DuelActiveOwner;
    UPROPERTY(Replicated) FVector_NetQuantizeNormal DuelDirection;
    UPROPERTY(Replicated) int32 DuelShotRevision=0;
    UPROPERTY(Replicated) bool DuelHit=false;
    int32 VisualDuelStage=-1,VisualDuelShot=-1;
    void AimDuel(APersonaCharacter* C,FVector Direction);
    void FireDuel(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 Request,FVector Direction);
    FTransform DuelWeaponPose() const;
    bool HasDuelWeapon(const APersonaCharacter* C) const;
    int32 VisualDuelSound=-1;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class USkeletalMeshComponent> Dealer;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class USkeletalMeshComponent> Opponent;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> OpponentChair;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class UTextRenderComponent> Status;
    FPersonaCasinoTableRecord Record;
    void Action(APersonaCharacter* C,const FString& Round,int32 Step,FName Operation,int32 Value=0);
    void Request(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 Request,FName Operation,int32 Amount);
    void SendView(APersonaCharacter* C,const FString& Feedback=FString());
    bool IsPoker() const;
    int32 MinimumRaise() const;
    bool CanRaise(const FPersonaCasinoParticipant& Player) const;
    static TArray<int32> PokerPayouts(const FPersonaCasinoTableRecord& Hand);
    void Sit(APersonaCharacter* C,int32 Seat);
    void Leave(APersonaCharacter* C,bool Force=false);
    void Menu(APersonaCharacter* C);
    void ResetRound();
    void Capture(FPersonaCasinoTableRecord& Out) const;
    void Restore(const FPersonaCasinoTableRecord& In);
    static int32 CountChips(APersonaCharacter* C);
    static bool Debit(APersonaCharacter* C,int32 Amount,bool Chips=true);
    static int32 Credit(APersonaCharacter* C,int32 Amount,bool Chips=true);
    void Collect(APersonaCharacter* C);
    static FVector RackPoint(int32 Seat);
    static FVector WagerPoint(int32 Seat);
    static FVector CardPoint(int32 Seat);
    static FRotator Facing(int32 Seat);
    UPROPERTY(EditAnywhere) TArray<FTransform> CameraViews;
    UPROPERTY(EditAnywhere) TArray<FVector> RestHands;
    FVector RestHand(int32 Seat,int32 Side) const;
    FTransform SeatView(int32 Seat) const;
    FString InteractionStage() const;
    float PresentationEnd=0;
    bool WasPresenting=false;
    void Peek(APersonaCharacter* C,bool Show);
    void Drop(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 Request,FName Role,int32 Value,int32 Amount,FVector Position);
    void SyncTableObjects();
    UFUNCTION(NetMulticast,Unreliable) void MulticastGesture(APersonaCharacter* C,FName Clip);
    TMap<TWeakObjectPtr<APersonaCharacter>,float> GestureEnds;
private:
    UPROPERTY() TArray<TObjectPtr<APersonaCasinoPiece>> Pieces;
    float Step=0;
    int32 VisualAnimation=-1;
    bool Restored=false;
    TSet<FString> Executing;
    TMap<FString,int32> SentViews;
    void Publish();
    void Save();
    void StartRound();
    void Deal();
    void NextTurn();
    void BetAction(int32 Index,FName Operation,int32 Amount=0);
    void StartPoker();
    void PokerTurn();
    void ResolvePoker();
    int32 ButtonIndex() const;
    void AdvanceStreet();
    void Resolve();
    void Finish();
    void BotAction();
    void TickDuel(float Delta);
    void BeginDuelStage(int32 Stage,float Seconds);
    void CompleteDuelTurn();
    void Claim(APersonaCharacter* C);
    void SyncPieces();
    void Showdown();
    APersonaCharacter* Character(const FString& Id) const;
    FPersonaCasinoParticipant* Player(const FString& Id);
    int32 Draw();
    APersonaCasinoPiece* Piece(FName PieceRole,int32 Seat,int32 Value,const FVector& Relative);
};
UCLASS()
class PERSONATRIAL_API APersonaCasinoCashier : public AActor,public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaCasinoCashier();
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    void Exchange(APersonaCharacter* C,int32 Revision,int32 Amount,bool Buy);
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(VisibleAnywhere) TObjectPtr<class USkeletalMeshComponent> Clerk;
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    UPROPERTY(Replicated) float ExchangeAnimationEnd=0;
    UPROPERTY(EditAnywhere) FVector ClerkOffset=FVector(-102,0,-112);
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    bool ClerkExchanging=false;
    UPROPERTY(EditAnywhere) FVector CounterOffset=FVector(-7,0,4.2f);
    UPROPERTY(EditAnywhere) FVector CustomerOffset=FVector(75,0,-18);
    UPROPERTY(Replicated) FString Customer;
    UPROPERTY() TArray<TObjectPtr<APersonaCasinoPiece>> Tender;
    void Drop(APersonaCharacter* C,int32 Revision,int64 Request,FName TenderKind,int32 Amount,FVector Point);
    void Grip(APersonaCharacter* C,APersonaCasinoPiece* Piece,FVector Point,int32 Amount,int64 Epoch);
    void Release(APersonaCharacter* C);
    void SendView(APersonaCharacter* C,const FString& Feedback=FString());
    void SyncTender(APersonaCharacter* C);
private:
    TMap<FString,int32> Revisions;
    TMap<FString,int64> Requests;
};
