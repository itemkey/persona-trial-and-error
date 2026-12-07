#include "PersonaCasinoTables.h"
#include "PersonaDisplay.h"
#include "Components/BoxComponent.h"
#include "PersonaCharacter.h"
#include "PersonaFramework.h"
#include "PersonaProgression.h"
#include "PersonaHub.h"
#include "PersonaSave.h"
#include "PersonaLoot.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Animation/AnimSequence.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Net/UnrealNetwork.h"
#include "Kismet/GameplayStatics.h"

namespace
{
float Now(UWorld* W){return W->GetGameState()?W->GetGameState()->GetServerWorldTimeSeconds():W->GetTimeSeconds();}
UPersonaItemDefinition* Currency(bool Chips){return LoadObject<UPersonaItemDefinition>(nullptr,Chips?TEXT("/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip"):TEXT("/Game/Persona/Progression/DA_Banknote.DA_Banknote"));}
int32 CashCount(APersonaCharacter* C,bool Chips){int32 N=0;if(C)for(auto P:C->Interaction->Slots)if(P && P->Definition && (Chips?P->Definition->bCasinoChip:P->Definition->bBanknote))N+=P->Quantity;return N;}
FString OpText(FName Op)
{
    if(Op==TEXT("ready"))return TEXT("Готов");if(Op==TEXT("leave"))return TEXT("Встать");if(Op==TEXT("call"))return TEXT("Уравнять");if(Op==TEXT("raise"))return TEXT("Повысить");if(Op==TEXT("fold"))return TEXT("Пас");if(Op==TEXT("hit"))return TEXT("Взять");if(Op==TEXT("stand"))return TEXT("Хватит");if(Op==TEXT("exchange"))return TEXT("Обмен");if(Op==TEXT("next"))return TEXT("Ход");if(Op==TEXT("claim"))return TEXT("Забрать");return Op.ToString();
}
}
UPersonaCasinoAssets* APersonaCasinoTable::Assets(){return LoadObject<UPersonaCasinoAssets>(nullptr,TEXT("/Game/Persona/Casino/DA_CasinoAssets.DA_CasinoAssets"));}
APersonaCasinoTable* APersonaCasinoTable::Get(UWorld* W,int32 Index){for(TActorIterator<APersonaCasinoTable>I(W);I;++I)if(I->TableIndex==Index)return *I;return nullptr;}
APersonaCasinoTable::APersonaCasinoTable()
{
    bReplicates=true;bAlwaysRelevant=true;PrimaryActorTick.bCanEverTick=true;SetNetUpdateFrequency(15);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Table")));
    Dealer=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Dealer"));Dealer->SetupAttachment(GetRootComponent());Dealer->SetRelativeLocation(FVector(0,-100,0));Dealer->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Dealer->SetCollisionResponseToAllChannels(ECR_Ignore);Dealer->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Dealer->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Opponent=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("SoloOpponent"));Opponent->SetupAttachment(GetRootComponent());Opponent->SetRelativeLocation(FVector(140,-135,0));Opponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);Opponent->SetVisibility(false);OpponentChair=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SoloChair"));OpponentChair->SetupAttachment(GetRootComponent());OpponentChair->SetRelativeLocation(FVector(140,-135,0));OpponentChair->SetCollisionEnabled(ECollisionEnabled::NoCollision);OpponentChair->SetVisibility(false);
    Status=CreateDefaultSubobject<UTextRenderComponent>(TEXT("TableStatus"));Status->SetupAttachment(GetRootComponent());Status->SetRelativeLocation(FVector(0,-90,145));Status->SetWorldSize(6);Status->SetRelativeRotation(FRotator(0,90,0));Status->SetHorizontalAlignment(EHTA_Center);
    Seats={FVector(-110,127,56),FVector(110,127,56),FVector(-200,-20,56),FVector(200,-20,56)};
}
void APersonaCasinoTable::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APersonaCasinoTable,TableIndex);DOREPLIFETIME(APersonaCasinoTable,Kind);DOREPLIFETIME(APersonaCasinoTable,Seats);DOREPLIFETIME(APersonaCasinoTable,VisiblePlayers);DOREPLIFETIME(APersonaCasinoTable,RoundId);DOREPLIFETIME(APersonaCasinoTable,Game);DOREPLIFETIME(APersonaCasinoTable,Phase);DOREPLIFETIME(APersonaCasinoTable,Revision);DOREPLIFETIME(APersonaCasinoTable,TurnSeat);DOREPLIFETIME(APersonaCasinoTable,Pot);DOREPLIFETIME(APersonaCasinoTable,Deadline);DOREPLIFETIME(APersonaCasinoTable,Message);DOREPLIFETIME(APersonaCasinoTable,Animation);DOREPLIFETIME(APersonaCasinoTable,AnimationRevision);DOREPLIFETIME(APersonaCasinoTable,WheelResult);DOREPLIFETIME(APersonaCasinoTable,SoloOpponent);DOREPLIFETIME(APersonaCasinoTable,DuelSoundRevision);DOREPLIFETIME(APersonaCasinoTable,DiceRollEnd);DOREPLIFETIME(APersonaCasinoTable,DiceOwner);DOREPLIFETIME(APersonaCasinoTable,DuelStage);DOREPLIFETIME(APersonaCasinoTable,DuelStageEnd);DOREPLIFETIME(APersonaCasinoTable,DuelActiveOwner);DOREPLIFETIME(APersonaCasinoTable,DuelDirection);DOREPLIFETIME(APersonaCasinoTable,DuelShotRevision);DOREPLIFETIME(APersonaCasinoTable,DuelHit);
}
void APersonaCasinoTable::BeginPlay()
{
    Super::BeginPlay();Dealer->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Persona/Characters/SK_Persona.SK_Persona")));
    Opponent->SetSkeletalMeshAsset(Dealer->GetSkeletalMeshAsset());if(auto A=Assets())if(auto Clip=A->Animations.FindRef(TEXT("TableLounge")))Opponent->PlayAnimation(Clip,true);if(auto A=Assets())OpponentChair->SetStaticMesh(A->NPCChair);
    Status->SetVisibility(false);
    if(HasAuthority())
    {
        Record.Table=TableIndex;Record.Format=2;Record.ModeChosen=Kind!=TEXT("Cards");Record.Game=Kind==TEXT("Cards")?FName(TEXT("holdem")):Kind==TEXT("Blackjack")?FName(TEXT("blackjack")):Kind==TEXT("Dice")?FName(TEXT("dice")):Kind==TEXT("Roulette")?FName(TEXT("roulette")):FName(TEXT("russian"));
        for(int32 I=0;I<Seats.Num();++I)
        {
            Piece(TEXT("Seat"),I,0,Seats[I]+FVector(0,0,15));
        }
        if(Kind==TEXT("Cards") || Kind==TEXT("Blackjack"))Piece(TEXT("Deck"),-1,0,FVector(45,-55,83.4f));
        if(Kind==TEXT("Roulette"))Piece(TEXT("Wheel"),-1,0,FVector(-70,0,82.5));
        Publish();
    }
}
APersonaCasinoPiece* APersonaCasinoTable::Piece(FName PieceRole,int32 Seat,int32 Value,const FVector& Relative)
{
    FActorSpawnParameters P;P.OverrideLevel=GetLevel();auto A=GetWorld()->SpawnActor<APersonaCasinoPiece>(GetActorLocation(),GetActorRotation(),P);if(!A)return nullptr;
    A->Table=this;A->PieceRole=PieceRole;A->Seat=Seat;A->Value=Value;A->AttachToComponent(GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);A->SetActorRelativeLocation(Relative);A->Started=Now(GetWorld());Pieces.Add(A);A->ForceNetUpdate();return A;
}
APersonaCharacter* APersonaCasinoTable::Character(const FString& Id) const
{for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && I->PersistentId==Id)return *I;return nullptr;}
FPersonaCasinoParticipant* APersonaCasinoTable::Player(const FString& Id){return Record.Players.FindByPredicate([&](const auto& P){return P.Id==Id;});}
int32 APersonaCasinoTable::CountChips(APersonaCharacter* C){return CashCount(C,true);}
bool APersonaCasinoTable::Debit(APersonaCharacter* C,int32 Amount,bool Chips)
{
    if(!C || Amount<0 || CashCount(C,Chips)<Amount)return false;
    const auto Items=C->Interaction->Slots;
    for(auto Item:Items)if(Item && Item->Definition && (Chips?Item->Definition->bCasinoChip:Item->Definition->bBanknote))
    {const int32 Take=FMath::Min(Amount,Item->Quantity);Item->Quantity-=Take;Amount-=Take;if(!Item->Quantity){C->Interaction->Remove(Item);Item->Destroy();}else Item->ForceNetUpdate();if(!Amount)break;}
    return Amount==0;
}
int32 APersonaCasinoTable::Credit(APersonaCharacter* C,int32 Amount,bool Chips)
{
    auto Def=Currency(Chips);if(!C || !Def || Amount<1)return 0;int32 Total=0;
    while(Amount>0)
    {
        int32 Space=0;for(auto Item:C->Interaction->Slots)Space+=!Item?Def->MaxStack:Item->Definition==Def?FMath::Max(0,Def->MaxStack-Item->Quantity):0;
        if(!Space)break;FPersonaInventoryRecord R;R.Definition=Def->GetPathName();R.Quantity=FMath::Min(Amount,FMath::Min(Space,Def->MaxStack));
        if(auto D=APersonaTrialDirector::Get(C->GetWorld());D && D->Run.Phase==EPersonaTrialPhase::Casino)R.TrialRun=D->Run.Id;
        auto Item=UPersonaLoot::Spawn(C->GetWorld(),R,C->GetActorTransform());if(!Item)break;
        const bool Stored=C->Interaction->Store(Item);const int32 Left=IsValid(Item) && !Item->Holder?Item->Quantity:0;const int32 Added=R.Quantity-Left;
        if(Left)Item->Destroy();Total+=Added;Amount-=Added;if(!Added || (!Stored && Left))break;
    }
    return Total;
}
void APersonaCasinoTable::Save()
{
    if(!HasAuthority())return;Publish();if(auto P=APersonaProgression::Get(GetWorld()))
    {auto Found=P->State.Tables.FindByPredicate([&](const auto& R){return R.Table==TableIndex;});FPersonaCasinoTableRecord Snapshot;Capture(Snapshot);if(Found)*Found=Snapshot;else P->State.Tables.Add(Snapshot);}
    GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();
}
void APersonaCasinoTable::Capture(FPersonaCasinoTableRecord& OutLifetimeProps) const{OutLifetimeProps=Record;OutLifetimeProps.Remaining=FMath::Max(0.f,Deadline-Now(GetWorld()));OutLifetimeProps.PresentationRemaining=FMath::Max(0.f,PresentationEnd-Now(GetWorld()));}
void APersonaCasinoTable::Restore(const FPersonaCasinoTableRecord& In)
{
    Record=In;Record.DuelResponseRemaining=0;if(Record.Phase!=0 || Kind!=TEXT("Cards"))Record.ModeChosen=true;PresentationEnd=Now(GetWorld())+Record.PresentationRemaining;
    if(Record.Format<2)
    {
        for(auto& P:Record.Players){if(!P.Bot && !Record.Settled)P.Pending+=P.Reserved+P.Spent;P.Reserved=P.Spent=P.Contribution=0;P.Ready=P.InRound=P.Fold=P.Finished=P.AllIn=false;P.Cards.Reset();P.ExecutionLeft=0;}
        Record.Players.RemoveAll([](const auto& P){return P.Bot;});Record.Phase=0;Record.Round.Reset();Record.Settled=true;Record.Revealed=false;Record.Deck.Reset();Record.Board.Reset();Record.Dealer.Reset();Record.Pot=0;Record.Remaining=0;Record.Format=2;
        Record.Game=Kind==TEXT("Cards")?FName(TEXT("holdem")):Kind==TEXT("Blackjack")?FName(TEXT("blackjack")):Kind==TEXT("Dice")?FName(TEXT("dice")):Kind==TEXT("Roulette")?FName(TEXT("roulette")):FName(TEXT("russian"));Record.Message=TEXT("Обновление правил: ставки прежней партии ожидают возврата в кассе");
    }
    Deadline=Record.Remaining>0?Now(GetWorld())+Record.Remaining:0;SentViews.Reset();Publish();SyncPieces();
    for(auto A:Pieces)if(IsValid(A) && A->PieceRole==TEXT("Card")){A->Start=A->GetRootComponent()->GetRelativeLocation();A->Started=Now(GetWorld())-1;A->ForceNetUpdate();}
}
void APersonaCasinoTable::Publish()
{
    DiceRollEnd=Record.DiceRollRemaining>0?Now(GetWorld())+Record.DiceRollRemaining:0;DiceOwner=Record.DiceOwner;DuelStage=Record.DuelStage;DuelStageEnd=Record.DuelStageRemaining>0?Now(GetWorld())+Record.DuelStageRemaining:0;DuelActiveOwner=Record.DuelOwner;DuelDirection=Record.DuelAim;DuelHit=Record.DuelLastShot==3 || Record.DuelLastShot==4;
    WheelResult=Record.Game==TEXT("roulette") && Record.Revealed && !Record.Results.IsEmpty()?Record.Results[0]:-1;
    RoundId=Record.Round;Game=Record.Game;Phase=Record.Phase;Revision=Record.Revision;Pot=Record.Pot;Message=Record.Message;TurnSeat=(Phase==2 || Phase==5) && Record.Players.IsValidIndex(Record.Turn)?Record.Players[Record.Turn].Seat:-1;
    SoloOpponent=Record.Players.ContainsByPredicate([](const auto& P){return P.Bot && P.InRound;});
    VisiblePlayers.Reset();for(const auto& P:Record.Players){FPersonaCasinoVisibleSeat V;V.Id=P.Id;V.Name=PersonaDisplayName(P.Name);V.LastAction=Record.Phase>0?P.LastAction:FString();V.LastActionSequence=P.LastActionSequence;V.Seat=P.Seat;V.Ready=P.Ready;V.Seated=P.Seated;V.InRound=P.InRound;V.Fold=P.Fold;V.Bet=P.Spent;V.Pending=P.Pending;V.Outcome=P.Outcome;V.Cards=P.Cards.Num();V.Stack=P.Reserved;V.Contribution=P.Contribution;V.AllIn=P.AllIn;VisiblePlayers.Add(V);}ForceNetUpdate();
}
FText APersonaCasinoTable::InteractionLabel_Implementation() const{return FText::FromString(TEXT("Поговорить"));}
void APersonaCasinoTable::Interact_Implementation(APersonaCharacter* C){Menu(C);}
void APersonaCasinoTable::Sit(APersonaCharacter* C,int32 Seat)
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !D || D->Run.Phase!=EPersonaTrialPhase::Casino || !C || !C->IsAlive() || C->bTransit || C->Vehicle || C->CasinoTable || !Seats.IsValidIndex(Seat))return;
    if(auto P=Player(C->PersistentId);P && P->InRound && Record.Phase>0 && P->Seat!=Seat){C->Interaction->ClientFeedback(TEXT("До конца текущей раздачи можно вернуться только на своё прежнее место."));return;}
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->CasinoTable==this && I->CasinoSeat==Seat){C->Interaction->ClientFeedback(TEXT("Место занято"));return;}
    if(FVector::DistSquared(C->GetActorLocation(),GetActorTransform().TransformPosition(Seats[Seat]))>FMath::Square(280.f))return;
    C->Interaction->CancelActions();C->Interaction->CloseLoot();C->CasinoTable=this;C->CasinoSeat=Seat;C->OnRep_CasinoSeat();C->ForceNetUpdate();
    if(!Player(C->PersistentId)){FPersonaCasinoParticipant P;P.Id=C->PersistentId;P.Name=C->GetPlayerState()?C->GetPlayerState()->GetPlayerName():TEXT("Участник");P.Seat=Seat;Record.Players.Add(P);}else if(Record.Phase==0)Player(C->PersistentId)->Seat=Seat;
    Player(C->PersistentId)->Seated=true;C->CasinoGripSequence=Player(C->PersistentId)->LastRequest;
    SyncPieces();Save();SendView(C);
}
void APersonaCasinoTable::Leave(APersonaCharacter* C,bool Force)
{
    if(!HasAuthority() || !C || C->CasinoTable!=this)return;
    const bool WasTurn=Record.Players.IsValidIndex(Record.Turn) && Record.Players[Record.Turn].Id==C->PersistentId;
    FVector Exit=C->GetActorLocation();bool Found=Force;
    if(!Force)
    {
        TArray<FVector> Candidates;if(Exits.IsValidIndex(C->CasinoSeat*2+1)){Candidates.Add(GetActorTransform().TransformPosition(Exits[C->CasinoSeat*2]));Candidates.Add(GetActorTransform().TransformPosition(Exits[C->CasinoSeat*2+1]));}
        for(int32 I=0;I<16;++I)Candidates.Add(GetActorLocation()+FVector(FMath::Cos(I*PI/8)*270,FMath::Sin(I*PI/8)*270,94));
        FCollisionQueryParams Q(SCENE_QUERY_STAT(CasinoStand),false,C);Q.AddIgnoredActor(this);for(auto A:Pieces)if(IsValid(A))Q.AddIgnoredActor(A);
        for(const auto& At:Candidates)
        {
            FHitResult Floor;if(!GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,100),At-FVector(0,0,180),ECC_Visibility,Q) || Floor.ImpactNormal.Z<.8f || FMath::Abs(Floor.ImpactPoint.Z-GetActorLocation().Z)>15)continue;
            const FVector P=Floor.ImpactPoint+FVector(0,0,94);if(!GetWorld()->OverlapBlockingTestByChannel(P,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,90),Q)){Exit=P;Found=true;break;}
        }
        if(!Found){SendView(C,TEXT("Проход у стула занят. Освободите место для выхода и нажмите E ещё раз."));return;}
    }
    if(auto P=Player(C->PersistentId))
    {
        if(P->InRound && !Record.Settled && !P->AllIn && Record.Phase<3)P->Fold=P->Finished=true;
        if(Record.Phase==1)P->InRound=false;
        if(P->InRound && !Record.Settled && !P->AllIn && Record.Phase==5)P->Fold=P->Finished=true;
        P->Pending+=P->Reserved;P->Reserved=0;P->Ready=P->Seated=P->WantsNext=false;
    }
    if(Record.DuelOwner==C->PersistentId && !(Record.DuelStage>=7 && Record.DuelPending<0)){Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelResponseRemaining=0;Record.DuelOwner.Reset();Record.DuelStep=0;}
    C->CasinoPeeking=false;C->CasinoGripPiece=nullptr;C->CasinoTable=nullptr;C->CasinoSeat=-1;C->OnRep_CasinoSeat();if(!Force)C->SetActorLocation(Exit,false,nullptr,ETeleportType::TeleportPhysics);C->ForceNetUpdate();
    Claim(C);++Record.Revision;
    if(Record.Phase==1 && IsPoker() && !Record.Players.ContainsByPredicate([](const auto& P){return P.InRound && !P.Bot;})){Finish();return;}
    if((Record.Phase==2 || Record.Phase==5) && IsPoker() && (WasTurn || Record.Players.FilterByPredicate([](const auto& P){return P.InRound && !P.Fold;}).Num()<=1))PokerTurn();else if(Record.Phase==2 && WasTurn)NextTurn();SyncPieces();Save();
}
void APersonaCasinoTable::Menu(APersonaCharacter* C){if(!C)return;if(C->CasinoTable==this)SendView(C);else if(C->Interaction)C->Interaction->ClientFeedback(TEXT("Садитесь на свободное место."));}
void APersonaCasinoTable::Claim(APersonaCharacter* C)
{if(auto P=Player(C->PersistentId);P && P->Pending>0){const int32 N=Credit(C,P->Pending);P->Pending-=N;if(P->Pending)C->Interaction->ClientFeedback(TEXT("Освободите место: фишки ожидают получения у стола."));}}
void APersonaCasinoTable::EndPlay(const EEndPlayReason::Type Reason)
{if(HasAuthority())for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->CasinoTable==this){I->CasinoTable=nullptr;I->CasinoSeat=-1;I->OnRep_CasinoSeat();}Super::EndPlay(Reason);}
void APersonaCasinoTable::Tick(float Delta)
{
    Super::Tick(Delta);const float Time=Now(GetWorld());TickDuel(Delta);
    for(auto It=GestureEnds.CreateIterator();It;++It)if(!It.Key().IsValid() || GetWorld()->GetTimeSeconds()>=It.Value()){if(auto C=It.Key().Get();C && C->CasinoTable==this)if(auto Clip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Persona/Casino/Animations/A_Casino_TableIdle.A_Casino_TableIdle")))C->GetMesh()->PlayAnimation(Clip,true);It.RemoveCurrent();}
    if(HasAuthority())
    {
        const bool Busy=Time<PresentationEnd;if(Busy!=WasPresenting){WasPresenting=Busy;++Record.Revision;SentViews.Reset();}
        if(!Restored){if(auto P=APersonaProgression::Get(GetWorld())){if(auto R=P->State.Tables.FindByPredicate([&](const auto& T){return T.Table==TableIndex;}))Restore(*R);Restored=true;}}
        if(Record.DiceRollRemaining>0){Record.DiceRollRemaining=FMath::Max(0.f,Record.DiceRollRemaining-Delta);if(Record.DiceRollRemaining==0){if(auto P=Player(Record.DiceOwner))P->LastAction=TEXT("Бросил кости");NextTurn();++Record.Revision;SyncPieces();Save();}}
        for(auto& P:Record.Players)if(P.ExecutionLeft>0)if(auto C=Character(P.Id);C && C->IsAlive())
        {
            if(Game!=TEXT("russian") && !Executing.Contains(P.Id)){Executing.Add(P.Id);if(auto Gun=GetWorld()->SpawnActor<APersonaDealerGun>(Dealer->GetComponentLocation()+FVector(0,0,120),(C->GetActorLocation()-Dealer->GetComponentLocation()).Rotation())){Gun->FireAt=Time+FMath::Max(.05f,P.ExecutionLeft-.15f);Gun->ForceNetUpdate();}}
            P.ExecutionLeft=FMath::Max(0.f,P.ExecutionLeft-Delta);if(P.ExecutionLeft==0){UGameplayStatics::ApplyDamage(C,10000,nullptr,this,UDamageType::StaticClass());Save();}
        }
        Step+=Delta;if(Step>=.1f)
        {
            Step=0;SyncTableObjects();
            for(auto& P:Record.Players)if(!P.Bot)
            {
                auto C=Character(P.Id);
                if(C && C->IsAlive() && !C->bOffline && !C->CasinoTable && !C->Vehicle && P.Seated && !C->bTransit){C->CasinoTable=this;C->CasinoSeat=P.Seat;C->OnRep_CasinoSeat();}
                if(P.InRound && !P.AllIn && C && !C->IsAlive())P.Fold=P.Finished=true;
            }
            if(Record.DiceRollRemaining<=0 && Record.DuelStage==0 && (Record.Phase==2 || Record.Phase==5) && Record.Players.IsValidIndex(Record.Turn) && (Record.Players[Record.Turn].Fold || Record.Players[Record.Turn].Finished)){NextTurn();++Record.Revision;SyncPieces();Save();}
            if(Record.Phase==0 && Deadline>0 && Time>=Deadline)StartRound();
            else if(Record.Phase==1 && Time>=Deadline)Deal();
            else if(Record.Phase==5 && Time>=Deadline){if(Record.Players.IsValidIndex(Record.Turn)){auto& P=Record.Players[Record.Turn];if(P.Bot)BotAction();else if(auto C=Character(P.Id))Action(C,RoundId,Revision,TEXT("exchange"));else{P.Finished=true;PokerTurn();++Record.Revision;SyncPieces();Save();}}}
            else if(Record.Phase==2 && Record.DiceRollRemaining<=0 && Record.DuelStage==0 && Time>=Deadline){if(Record.Players.IsValidIndex(Record.Turn)){auto& P=Record.Players[Record.Turn];if(P.Bot)BotAction();else if(Game==TEXT("blackjack"))Action(Character(P.Id),RoundId,Revision,TEXT("stand"));else if(auto C=Character(P.Id);C && C->IsAlive() && C->CasinoTable==this)Action(C,RoundId,Revision,IsPoker() && Record.CurrentBet<=P.Contribution?TEXT("call"):TEXT("fold"));else{P.Fold=P.Finished=true;NextTurn();++Record.Revision;SyncPieces();Save();}}}
            else if(Record.Phase==3 && Time>=Deadline)Resolve();
            // Results remain on the physical table until a player explicitly prepares another hand.
            for(auto A:Pieces)if(IsValid(A) && A->PieceRole==TEXT("Card"))if(auto C=Character(A->OwnerId);C && A->GetOwner()!=C->GetController()){A->SetOwner(C->GetController());A->ForceNetUpdate();}
            Publish();
            for(const auto& P:Record.Players)if(P.Seated && (!SentViews.Contains(P.Id) || SentViews[P.Id]!=Record.Revision))if(auto C=Character(P.Id);C && C->CasinoTable==this)SendView(C);
        }
    }
    if(auto A=Assets();A && VisualAnimation!=AnimationRevision)
    {VisualAnimation=AnimationRevision;if(auto Clip=A->Animations.FindRef(Animation))Dealer->PlayAnimation(Clip,Animation==TEXT("Idle"));}
    if(VisualDuelSound!=DuelSoundRevision){if(VisualDuelSound>=0 && DuelSoundRevision>0)if(auto A=Assets())if(auto Sound=A->Sounds.FindRef(TEXT("Dry")))UGameplayStatics::PlaySoundAtLocation(this,Sound,GetActorLocation()+FVector(0,0,100),.5f);VisualDuelSound=DuelSoundRevision;}
    Opponent->SetVisibility(SoloOpponent);OpponentChair->SetVisibility(SoloOpponent);
    const FString Counter=Phase==0 && Deadline>Time?FString::Printf(TEXT("\nНабор: %.0f"),Deadline-Time):FString();
    const FString GameName=Game==TEXT("draw")?TEXT("ПОКЕР"):Game==TEXT("holdem")?TEXT("ХОЛДЕМ"):Game==TEXT("blackjack")?TEXT("БЛЭКДЖЕК"):Game==TEXT("dice")?TEXT("КОСТИ"):Game==TEXT("roulette")?TEXT("РУЛЕТКА"):TEXT("ДУЭЛЬ");Status->SetText(FText::FromString(GameName+FString::Printf(TEXT(" · банк %d"),Pot)+Counter+TEXT("\n")+Message));
}

APersonaCasinoPiece::APersonaCasinoPiece()
{
    bReplicates=true;bAlwaysRelevant=true;PrimaryActorTick.bCanEverTick=true;SetReplicateMovement(true);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("PieceRoot")));Mesh=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Piece"));Mesh->SetupAttachment(GetRootComponent());Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);Mesh->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
    for(int32 I=0;I<8;++I){auto Stack=CreateDefaultSubobject<UInstancedStaticMeshComponent>(FName(*FString::Printf(TEXT("Stack%d"),I)));Stack->SetupAttachment(GetRootComponent());Stack->SetCollisionEnabled(ECollisionEnabled::NoCollision);Stacks.Add(Stack);}
    auto Hitbox=CreateDefaultSubobject<UBoxComponent>(TEXT("CardHitbox"));Hitbox->SetupAttachment(Mesh);Hitbox->SetBoxExtent(FVector(3.9f,5.5f,.4f));Hitbox->SetCollisionEnabled(ECollisionEnabled::NoCollision);Hitbox->SetCollisionResponseToAllChannels(ECR_Ignore);Hitbox->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Hitbox->SetGenerateOverlapEvents(false);Hitbox->SetCanEverAffectNavigation(false);
    Label=CreateDefaultSubobject<UTextRenderComponent>(TEXT("Action"));Label->SetupAttachment(Mesh);Label->SetRelativeLocation(FVector(0,0,60));Label->SetRelativeRotation(FRotator(90,90,0));Label->SetWorldSize(4);Label->SetAbsolute(false,false,true);Label->SetRelativeScale3D(FVector::OneVector);Label->SetHorizontalAlignment(EHTA_Center);
}
void APersonaCasinoPiece::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaCasinoPiece,Table);DOREPLIFETIME(APersonaCasinoPiece,Cashier);DOREPLIFETIME(APersonaCasinoPiece,PieceRole);DOREPLIFETIME(APersonaCasinoPiece,Seat);DOREPLIFETIME(APersonaCasinoPiece,Value);DOREPLIFETIME(APersonaCasinoPiece,PublicFace);DOREPLIFETIME(APersonaCasinoPiece,OwnerId);DOREPLIFETIME_CONDITION(APersonaCasinoPiece,PrivateFace,COND_OwnerOnly);DOREPLIFETIME(APersonaCasinoPiece,Start);DOREPLIFETIME(APersonaCasinoPiece,Started);DOREPLIFETIME(APersonaCasinoPiece,Amount);}
FText APersonaCasinoPiece::InteractionLabel_Implementation() const
{if(Cashier)return FText::FromString(TEXT("Обмен"));if(PieceRole==TEXT("Seat"))return FText::FromString(TEXT("Сесть"));if(PieceRole==TEXT("Card")){auto PC=GetWorld()->GetFirstPlayerController();auto C=PC?Cast<APersonaCharacter>(PC->GetPawn()):nullptr;if(C && C->CasinoTable==Table && C->PersistentId==OwnerId)return FText::FromString(TEXT("Посмотреть карты"));}return FText::GetEmpty();}
void APersonaCasinoPiece::Interact_Implementation(APersonaCharacter* C)
{if(!HasAuthority() || !C)return;if(Cashier){Cashier->Interact_Implementation(C);return;}if(!Table)return;if(PieceRole==TEXT("Seat"))Table->Sit(C,Seat);else if(C->CasinoTable==Table && (Seat<0 || C->CasinoSeat==Seat) && (PieceRole!=TEXT("Card") || C->CasinoSeat==Seat))Table->Action(C,Table->RoundId,Table->Revision,PieceRole,Value);}
