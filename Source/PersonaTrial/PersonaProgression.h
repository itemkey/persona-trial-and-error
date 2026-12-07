#pragma once
#include "CoreMinimal.h"
#include "PersonaInteraction.h"
#include "Blueprint/UserWidget.h"
#include "PersonaCasinoState.h"
#include "PersonaProgression.generated.h"

USTRUCT()
struct FPersonaCasinoRound
{
    GENERATED_BODY()
    UPROPERTY() FString Owner;
    UPROPERTY() FString Id;
    UPROPERTY() FString Game;
    UPROPERTY() TArray<int32> Deck;
    UPROPERTY() TArray<int32> Player;
    UPROPERTY() TArray<int32> House;
    UPROPERTY() TArray<int32> Board;
    UPROPERTY() TArray<int32> Results;
    UPROPERTY() int32 Cursor=0;
    UPROPERTY() int32 Street=0;
    UPROPERTY() int32 Escrow=0;
    UPROPERTY() int32 Pot=0;
    UPROPERTY() int32 Contribution=0;
    UPROPERTY() int32 Step=0;
    UPROPERTY() int32 Danger=0;
    UPROPERTY() bool Raised=false;
    UPROPERTY() bool Done=true;
    UPROPERTY() FString Message;
    UPROPERTY() bool ExecutionPending=false;
    UPROPERTY() float ExecutionElapsed=0;
};
USTRUCT()
struct FPersonaProgressRecord
{
    GENERATED_BODY()
    UPROPERTY() int32 Installed=0;
    UPROPERTY() int32 Delivered=0;
    UPROPERTY() FTransform Workbench;
    UPROPERTY() int32 CasinoWins=0;
    UPROPERTY() FString RewardOwner;
    UPROPERTY() FString RewardItem;
    UPROPERTY() FPersonaCasinoRound Round;
    UPROPERTY() TArray<FPersonaCasinoTableRecord> Tables;
    UPROPERTY() TArray<FPersonaCasinoRefund> Refunds;
    UPROPERTY() TMap<FString,int64> CashierRequests;
    UPROPERTY() TMap<FString,int32> CashierRevisions;
    UPROPERTY() bool CasinoMigrated=false;
};
UCLASS()
class PERSONATRIAL_API APersonaProgression : public AActor, public IPersonaInteractable
{
    GENERATED_BODY()
public:
    APersonaProgression();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static APersonaProgression* Get(UWorld* W);
    UPROPERTY(ReplicatedUsing=Refresh) int32 Installed=0;
    UPROPERTY(Replicated) int32 Delivered=0;
    UPROPERTY(Replicated) int32 CasinoWins=0;
    UPROPERTY() FPersonaProgressRecord State;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
    UFUNCTION() void Refresh();
    virtual FText InteractionLabel_Implementation() const override;
    virtual void Interact_Implementation(APersonaCharacter* C) override;
    bool Placement(APersonaCharacter* C,float Yaw,FTransform& At) const;
    void Install(APersonaCharacter* C,float Yaw);
    void OpenCasino(APersonaCharacter* C);
    void CasinoAction(APersonaCharacter* C,const FString& Id,int32 Step,const FString& Action,int32 Value);
    void Capture(FPersonaProgressRecord& Out);
    void Restore(const FPersonaProgressRecord& In);
    void DeliveredCargo();
    FString Status() const;
    static int64 PokerValue(const TArray<int32>& Cards);
    void RecordTableVictory(APersonaCharacter* C,FName Game);
    void MigrateCasinoRefunds();
private:
    TWeakObjectPtr<AActor> ExecutionGun;
    int32 Draw();
    bool Pay(APersonaCharacter* C,int32 Amount);
    void Credit(APersonaCharacter* C,int32 Amount);
    void Resolve(APersonaCharacter* C,int32 Outcome,int32 Payout=-1);
    void SendView(APersonaCharacter* C);
    void Claim(APersonaCharacter* C);
    void Save();
};
UCLASS()
class APersonaDealerGun : public AActor
{
    GENERATED_BODY()
public:
    APersonaDealerGun();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
    UPROPERTY(Replicated) float FireAt=0;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    float Age=0;
    UPROPERTY(Replicated) FVector Hand=FVector::ZeroVector;
    bool Fired=false;
};
UCLASS()
class UPersonaCasinoButton : public UUserWidget
{
    GENERATED_BODY()
public:
    FString Action;
    int32 Value=0;
    UPROPERTY() TObjectPtr<class UPersonaCasinoPanel> Panel;
    UPROPERTY() TObjectPtr<class UButton> Control;
    UPROPERTY() TObjectPtr<class UTextBlock> Caption;
    void State(const FString& Label,bool Enabled,const FString& Reason);
    void Setup(UPersonaCasinoPanel* InPanel,const FString& Label,const FString& InAction,int32 InValue=0);
    UFUNCTION() void Click();
};
UCLASS()
class UPersonaCasinoPanel : public UUserWidget
{
    GENERATED_BODY()
public:
    FString RoundId;
    int32 Step=0;
    int32 ExchangeMask=0;
    UPROPERTY() TObjectPtr<class UVerticalBox> List;
    void Update(const FString& Id,int32 InStep,const FString& Text,const TArray<FString>& Actions);
    void Action(const FString& Value,int32 Param);
    void Close();
    virtual FReply NativeOnKeyDown(const FGeometry& G,const FKeyEvent& E) override;
    virtual int32 NativePaint(const FPaintArgs& Args,const FGeometry& G,const FSlateRect& Cull,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool Enabled) const override;
    virtual void NativeTick(const FGeometry& G,float Delta) override;
    void UpdateTable(const FString& Text,const TArray<FString>& Actions);
    void TableAction(const FString& Action,int32 Param=0);
    void BuildTable();
    void TickTable(float Delta);
    void TryDuelFire();
    FVector TableAimDirection() const;
    float DuelAimSend=0;
    void RefreshTableControls();
    void SessionAction(const FString& Operation,int32 Value=0);
    void OpenSessionDialog(const FString& Kind,const FString& Text=FString());
    bool SessionBack();
    void SetPeek(bool Show);
    void SetTableLook(bool Show);
    void TickInspection(float Delta);
    void ClearInspection();
    void ToggleInspection(const FString& Owner=FString());
    bool CanInspect() const;
    int32 PaintInspection(const FGeometry&,FSlateWindowElementList&,int32) const;
    FString InspectionOwner;
    bool InspectionHit() const;
    int32 RouletteChoiceAtPointer() const;
    bool InspectPublic=false;
    FString InspectionKey;
    UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> InspectionMeshes;
    UPROPERTY() TMap<FString,TObjectPtr<class UWidget>> SessionContainers;
    UPROPERTY() TObjectPtr<class UTextBlock> SessionHint;
    FVector2D InspectionMin=FVector2D::ZeroVector,InspectionMax=FVector2D::ZeroVector;
    FTransform InspectionTransform;
    FVector2D InspectionTitle=FVector2D::ZeroVector,InspectionPlayerTitle=FVector2D::ZeroVector;
    virtual void NativeDestruct() override;
    bool PointerClerk() const;
    int32 PaintParticipants(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const;
    UPROPERTY() TObjectPtr<class UCanvasPanel> SessionCanvas;
    UPROPERTY() TObjectPtr<class UBorder> SessionBar;
    UPROPERTY() TObjectPtr<class UTextBlock> SessionStatus;
    UPROPERTY() TObjectPtr<class UTextBlock> SessionMode;
    UPROPERTY() TObjectPtr<class UBorder> SessionDialog;
    UPROPERTY() TObjectPtr<class UVerticalBox> DialogBody;
    UPROPERTY() TObjectPtr<class USizeBox> SessionWidth;
    UPROPERTY() TObjectPtr<class UHorizontalBox> SessionActionRow;
    UPROPERTY() TObjectPtr<class UHorizontalBox> SessionUtilityRow;
    UPROPERTY() TMap<FString,TObjectPtr<UPersonaCasinoButton>> SessionControls;
    UPROPERTY() TArray<TObjectPtr<UPersonaCasinoButton>> ExchangeControls;
    UPROPERTY() TArray<TObjectPtr<UPersonaCasinoButton>> DialogButtons;
    FString DialogKind;
    FString ControlsGame;
    bool CashierGreetingShown=false;
    bool HintsEnabled=true;
    int32 SeenHints=0;
    float HintUntil=0;
    virtual FReply NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& E) override;
    virtual FReply NativeOnMouseButtonUp(const FGeometry& G,const FPointerEvent& E) override;
    virtual FReply NativeOnMouseMove(const FGeometry& G,const FPointerEvent& E) override;
    virtual FReply NativeOnMouseWheel(const FGeometry& G,const FPointerEvent& E) override;
    UPROPERTY() TObjectPtr<class APersonaCasinoPiece> HoverPiece;
    UPROPERTY() TObjectPtr<class APersonaCasinoPiece> DragPiece;
    FVector2D TablePointer=FVector2D::ZeroVector;
    FVector TablePoint=FVector::ZeroVector;
    float TableFeedbackUntil=0;
    float TableGripSend=0;
    bool TableCameraPlaced=false;
    FString DragHand;
    int32 DragRevision=0;
    int64 DragEpoch=0;
    bool PointerWorld(FVector& Point,class APersonaCasinoPiece*& Piece) const;
    void CancelTableDrag();
    bool TableMode=false,TableLook=false,InspectCards=false,ShowRules=false,WaitingTable=false;
    bool CashierMode=false;
    UPROPERTY() TObjectPtr<class APersonaCasinoCashier> PhysicalCashier;
    void UpdateCashier(const FString& Text);
    void TickCashier(float Delta);
    FString AmountMode;
    int32 SelectedAmount=100;
    int64 TableSequence=0,InFlightRequest=0;
    TSharedPtr<class FJsonObject> TableData;
    TArray<FString> TableActions;
    UPROPERTY() TObjectPtr<class UEditableTextBox> TableAmount;
    UPROPERTY() TArray<TObjectPtr<UPersonaCasinoButton>> TableButtons;
    UPROPERTY() TObjectPtr<class UTextBlock> TableClock;
    UPROPERTY() TObjectPtr<class UTextBlock> TableResponse;
    UPROPERTY() TObjectPtr<class UTextBlock> TableAmountHint;
    UFUNCTION() void TableAmountChanged(const FText& Text);
    bool LockMode=false;
    int32 LockPhase=0;
    float PickAngle=0,PlugTurn=0,LockStrain=0,LockClock=0,LockSend=0;
};
