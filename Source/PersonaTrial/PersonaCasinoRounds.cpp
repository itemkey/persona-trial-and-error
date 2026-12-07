#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaHub.h"
#include "PersonaSave.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"

namespace
{
float Time(UWorld* W){return W->GetGameState()?W->GetGameState()->GetServerWorldTimeSeconds():W->GetTimeSeconds();}
int32 BJ(const TArray<int32>& Cards){int32 Sum=0,A=0;for(int32 C:Cards){const int32 R=C%13+2;Sum+=R==14?11:FMath::Min(10,R);A+=R==14;}while(Sum>21 && A-->0)Sum-=10;return Sum;}
bool Poker(FName G){return G==TEXT("draw") || G==TEXT("holdem");}
}
int32 APersonaCasinoTable::Draw(){check(Record.Deck.IsValidIndex(Record.Cursor));return Record.Deck[Record.Cursor++];}
void APersonaCasinoTable::Action(APersonaCharacter* C,const FString& Round,int32 InStep,FName Op,int32 Value)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || C->CasinoTable!=this || C->CasinoSeat<0)return;
    auto P=Player(C->PersistentId);if(!P)return;
    if(Op==TEXT("view")){SendView(C);return;}
    if(Op==TEXT("leave")){Leave(C);return;}
    if(Round!=Record.Round || (InStep!=Record.Revision && !(Record.Phase==0 && Op==TEXT("ready") && !P->Ready && InStep>=Record.Revision-4)))return;
    if(Op==TEXT("claim")){Claim(C);if(auto Progress=APersonaProgression::Get(GetWorld()))Progress->RecordTableVictory(C,NAME_None);++Record.Revision;Save();return;}
    if(Record.Phase==0)
    {
        if(Op==TEXT("choose") && Kind==TEXT("Cards") && (Value==0 || Value==1))
        {
            if(Record.Players.ContainsByPredicate([](const auto& X){return X.Ready && !X.Bot;}))return;
            Record.Game=Value==0?TEXT("holdem"):TEXT("draw");Deadline=0;
        }
        else if(Op==TEXT("buyin") && IsPoker() && !P->Ready)
        {
            if(Value<(P->Reserved?1:100) || Value>1000 || P->Reserved+Value>1000 || !Debit(C,Value))return;
            P->BuyIn=P->Reserved+Value;P->Reserved+=Value;
        }
        else if(Op==TEXT("bet") && Record.Game==TEXT("roulette") && Value>=0 && Value<=40)P->BetChoice=Value;
        else if(Op==TEXT("ready"))
        {
            if(!Record.ModeChosen)return;
            if(InStep<=P->LastReadyRequest)return;
            if(P->Ready){if(!IsPoker()){P->Pending+=P->Reserved;P->Reserved=0;Claim(C);}P->Ready=false;}
            else {if(!IsPoker()){Claim(C);if(!Debit(C,10)){C->Interaction->ClientFeedback(TEXT("Недостаточно фишек. Купите их у кассира."));return;}P->Reserved=10;}else if(P->Reserved<=0)return;P->Ready=true;if(!Deadline)Deadline=Time(GetWorld())+10;}
            P->LastReadyRequest=InStep;bool Any=false,All=true;
            for(const auto& Other:Record.Players)if(!Other.Bot)if(auto Ch=Character(Other.Id);Ch && Ch->IsAlive() && !Ch->bOffline && Ch->CasinoTable==this){Any|=Other.Ready;All&=Other.Ready;}
            if(!Any)Deadline=0;else if(All){++Record.Revision;StartRound();return;}
        }else return;
        ++Record.Revision;Save();return;
    }
    const int32 Index=int32(P-Record.Players.GetData());if(Index!=Record.Turn || !P->InRound || P->Fold || P->Finished)return;
    if(Record.Phase==5 && Record.Game==TEXT("draw"))
    {
        if(Op==TEXT("Card") && Value>=0 && Value<5)P->Selection^=1<<Value;
        else if(Op==TEXT("exchange")){for(int32 I=0;I<5;++I)if(P->Selection&(1<<I))P->Cards[I]=Draw();P->Selection=0;P->Finished=true;Animation=TEXT("Deal");++AnimationRevision;PokerTurn();}
        else return;
        ++Record.Revision;SyncPieces();Save();return;
    }
    if(Record.Phase!=2)return;
    if(IsPoker()){BetAction(Index,Op,Value);return;}
    if(Record.Game==TEXT("russian") && Op==TEXT("fold")){Record.DuelOwner=P->Id;Record.DuelPending=-2;BeginDuelStage(5,Assets()?Assets()->DuelPickupSeconds:1.1f);return;}
    if(Op==TEXT("fold")){P->Fold=P->Finished=true;if(Record.Game==TEXT("russian")){P->Outcome=-1;P->ExecutionLeft=2.5f;}}
    else if(Record.Game==TEXT("blackjack") && (Op==TEXT("hit") || Op==TEXT("stand")))
    {if(Op==TEXT("hit")){P->Cards.Add(Draw());P->Finished=BJ(P->Cards)>=21;Animation=TEXT("Deal");++AnimationRevision;}else P->Finished=true;}
    else if(Record.Game==TEXT("dice") && Op==TEXT("roll")){if(Record.DiceRollRemaining>0)return;P->Finished=true;P->LastAction=TEXT("Бросает кости");Record.DiceOwner=P->Id;Record.DiceRollRemaining=Assets()?Assets()->DiceRollSeconds:3.f;Deadline=Time(GetWorld())+Record.DiceRollRemaining;MulticastGesture(C,TEXT("PlayerThrow"));++Record.Revision;SyncPieces();Save();return;}
    else if(Record.Game==TEXT("russian") && Op==TEXT("next"))
    {if(Record.DuelStage!=0)return;Record.DuelOwner=P->Id;Record.DuelAim=(Dealer->GetComponentLocation()+FVector(0,0,120)-C->GetPawnViewLocation()).GetSafeNormal();Record.DuelPending=0;BeginDuelStage(1,Assets()?Assets()->DuelPickupSeconds:1.1f);return;}
    else return;
    ++Record.Revision;if(P->Finished)NextTurn();else Deadline=Time(GetWorld())+60;SyncPieces();Save();
}
void APersonaCasinoTable::StartRound()
{
    if(Record.Phase!=0)return;if(IsPoker()){StartPoker();return;}Record.Players.RemoveAll([](const auto& P){return P.Bot;});Record.Players.StableSort([](const auto& A,const auto& B){return A.Seat<B.Seat;});int32 N=0;
    for(auto& P:Record.Players)
    {
        auto C=Character(P.Id);P.InRound=P.Ready && C && C->CasinoTable==this && C->IsAlive() && !C->bOffline;
        if(!P.InRound){P.Pending+=P.Reserved;P.Reserved=0;P.Ready=false;continue;}
        ++N;P.Cards.Reset();P.Spent=0;P.Contribution=0;P.Fold=P.Acted=P.Finished=false;P.Selection=0;P.Outcome=P.LastPayout=0;P.LastAction.Reset();P.WantsNext=false;
    }
    if(!N){Deadline=0;Save();return;}
    if(N==1 && Poker(Record.Game)){FPersonaCasinoParticipant Bot;Bot.Id=TEXT("HOUSE");Bot.Name=TEXT("Соперник");Bot.Seat=4;Bot.Bot=Bot.Ready=Bot.InRound=true;Bot.Reserved=Record.Game==TEXT("holdem")?120:10;Record.Players.Add(Bot);}
    Record.DiceRollRemaining=0;Record.DiceOwner.Reset();Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelFired=false;Record.DuelResponseRemaining=0;Record.DuelOwner.Reset();Record.DuelLastShot=0;
    Record.Round=FGuid::NewGuid().ToString();Record.Phase=1;Record.Settled=Record.Revealed=false;Record.Deck.Reset();Record.Dealer.Reset();Record.Board.Reset();Record.Results.Reset();Record.Cursor=Record.DealCount=Record.Street=Record.Turn=Record.Raises=Record.Pot=Record.DuelStep=0;
    FRandomStream Random(FMath::Rand());for(int32 I=0;I<52;++I)Record.Deck.Add(I);for(int32 I=51;I>0;--I)Record.Deck.Swap(I,Random.RandRange(0,I));Record.Danger=Random.RandRange(0,5);
    if(Record.Game==TEXT("dice")){for(int32 I=0;I<2+Record.Players.Num()*2;++I)Record.Results.Add(Random.RandRange(1,6));}
    if(Record.Game==TEXT("roulette"))Record.Results.Add(Random.RandRange(0,36));
    if(Record.Game==TEXT("russian"))for(int32 I=0;I<Record.Players.Num();++I)Record.Results.Add(Random.RandRange(0,5));
    Record.Message=TEXT("Раздача");Deadline=Time(GetWorld())+.8f;Animation=TEXT("Shuffle");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::Deal()
{
    if(Record.Phase!=1)return;const int32 Cards=Record.Game==TEXT("draw")?5:Record.Game==TEXT("holdem") || Record.Game==TEXT("blackjack")?2:0;
    if(Record.DealCount<Cards)
    {
        // Card counts and the completed lap are already persisted. Resume the next
        // recipient after a reload without rerolling or adding another card.
        bool Dealt=false;for(auto& P:Record.Players)if(P.InRound && P.Cards.Num()<=Record.DealCount){P.Cards.Add(Draw());Dealt=true;break;}
        if(!Dealt && Record.Game==TEXT("blackjack") && Record.Dealer.Num()<=Record.DealCount){Record.Dealer.Add(Draw());Dealt=true;}
        if(!Dealt){++Record.DealCount;Deal();return;}
        Deadline=Time(GetWorld())+.8f;Animation=TEXT("Deal");++AnimationRevision;++Record.Revision;SyncPieces();Save();return;
    }
    if(IsPoker())
    {
        if(Record.Game==TEXT("holdem")){Draw();for(int32 I=0;I<3;++I)Record.Board.Add(Draw());Draw();Record.Board.Add(Draw());Draw();Record.Board.Add(Draw());}
        TArray<int32> Active;for(int32 I=0;I<Record.Players.Num();++I)if(Record.Players[I].InRound)Active.Add(I);
        const int32 B=Active.IndexOfByKey(ButtonIndex());const int32 SB=Active[(B+(Active.Num()==2?0:1))%Active.Num()];const int32 BB=Active[(Active.IndexOfByKey(SB)+1)%Active.Num()];
        for(int32 I:{SB,BB}){auto& P=Record.Players[I];const int32 Amount=FMath::Min(P.Reserved,I==SB?5:10);P.Reserved-=Amount;P.Spent=P.Contribution=Amount;P.AllIn=P.Reserved==0;Record.Pot+=Amount;P.LastAction=(I==SB?TEXT("Малый блайнд "):TEXT("Большой блайнд "))+FString::FromInt(Amount);++P.LastActionSequence;}
        Record.CurrentBet=10;Record.LastFullRaise=10;Record.Phase=2;Record.Turn=BB;PokerTurn();++Record.Revision;SyncPieces();Save();return;
    }
    for(auto& P:Record.Players)if(P.InRound){P.Reserved-=10;P.Spent=10;Record.Pot+=10;}
    Record.Phase=2;Record.Turn=-1;NextTurn();++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::NextTurn()
{
    if(IsPoker()){PokerTurn();return;}
    if(Record.Game==TEXT("roulette")){Showdown();return;}
    int32 Alive=0;for(const auto& P:Record.Players)Alive+=P.InRound && !P.Fold;
    if(Poker(Record.Game) && Alive<=1){Showdown();return;}
    for(int32 I=1;I<=Record.Players.Num();++I)
    {
        const int32 Index=(Record.Turn+I+Record.Players.Num())%Record.Players.Num();const auto& P=Record.Players[Index];
        const bool Needs=Record.Game==TEXT("holdem")?(!P.Acted || P.Contribution<Record.CurrentBet):!P.Finished;
        if(P.InRound && !P.Fold && Needs){Record.Turn=Index;if(Record.Game==TEXT("russian") && Record.DuelStep==0 && Record.Results.IsValidIndex(Index))Record.Danger=Record.Results[Index];Record.Message=P.Bot?TEXT("Ход соперника"):FString::Printf(TEXT("Ход: место %d"),P.Seat+1);Deadline=Time(GetWorld())+(P.Bot?1.5f:30.f);return;}
    }
    if(Record.Game==TEXT("holdem"))AdvanceStreet();else Showdown();
}
void APersonaCasinoTable::AdvanceStreet()
{
    if(++Record.Street>=4){Showdown();return;}
    Record.CurrentBet=Record.Raises=0;for(auto& P:Record.Players){P.Acted=false;P.Contribution=0;}Record.Turn=-1;Animation=TEXT("Deal");++AnimationRevision;NextTurn();
}
void APersonaCasinoTable::Showdown()
{
    if(Record.Game==TEXT("roulette"))WheelResult=Record.Results[0];
    Record.Phase=3;int32 Live=0;for(const auto& P:Record.Players)Live+=P.InRound && !P.Fold;Record.Revealed=!IsPoker() || Live>1;Record.Message=TEXT("Вскрытие");
    if(Record.Game==TEXT("blackjack"))while(BJ(Record.Dealer)<17)Record.Dealer.Add(Draw());
    Deadline=Time(GetWorld())+(Record.Game==TEXT("roulette")?6.f:Record.Game==TEXT("dice")?(Assets()?Assets()->DiceDealerRollSeconds:4.f):2.f);Animation=Record.Game==TEXT("dice")?TEXT("RollDice"):Record.Game==TEXT("roulette")?TEXT("SpinWheel"):TEXT("Reveal");++AnimationRevision;SyncPieces();
}
void APersonaCasinoTable::BotAction()
{
    if(!Record.Players.IsValidIndex(Record.Turn))return;auto& P=Record.Players[Record.Turn];
    if(IsPoker() && Record.Phase==2)
    {
        auto Known=P.Cards;if(Record.Game==TEXT("holdem"))for(int32 I=0;I<(Record.Street==0?0:Record.Street==1?3:Record.Street==2?4:5);++I)Known.Add(Record.Board[I]);
        const bool Weak=Known.Num()>=5 && APersonaProgression::PokerValue(Known)<759375;const bool Fold=Weak && Record.CurrentBet-P.Contribution>P.Reserved/3 && Record.Street>0;const bool Raise=!Weak && CanRaise(P) && P.Reserved+P.Contribution>=MinimumRaise() && FMath::RandRange(0,3)==0;BetAction(Record.Turn,Fold?TEXT("fold"):Raise?TEXT("raise"):TEXT("call"),MinimumRaise());
    }
    else
    {
        TMap<int32,int32> Counts;for(int32 C:P.Cards)++Counts.FindOrAdd(C%13);for(int32& C:P.Cards)if(Counts[C%13]==1 && C%13<9)C=Draw();P.Finished=true;P.LastAction=TEXT("Обменял карты");++P.LastActionSequence;++Record.Revision;NextTurn();SyncPieces();Save();
    }
}
void APersonaCasinoTable::Resolve()
{
    if(Record.Settled || Record.Phase!=3)return;Record.Settled=true;if(IsPoker()){ResolvePoker();return;}
    TArray<int32> Winners;
    if(Poker(Record.Game))
    {
        int64 Best=-1;for(int32 I=0;I<Record.Players.Num();++I){const auto& P=Record.Players[I];if(!P.InRound || P.Fold)continue;auto Cards=P.Cards;if(Record.Game==TEXT("holdem"))Cards.Append(Record.Board);const int64 Score=APersonaProgression::PokerValue(Cards);if(Score>Best){Best=Score;Winners.Reset();}if(Score==Best)Winners.Add(I);}
    }
    int32 SplitRemainder=Winners.Num()?Record.Pot%Winners.Num():0;
    const TArray<int32> Reds={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36};
    for(int32 I=0;I<Record.Players.Num();++I)
    {
        auto& P=Record.Players[I];if(!P.InRound)continue;int32 Payout=0;
        if(Poker(Record.Game)){if(Winners.Contains(I))Payout=Record.Pot/Winners.Num()+(SplitRemainder-->0?1:0);P.Outcome=Payout>P.Spent?1:Payout==P.Spent?0:-1;}
        else if(Record.Game==TEXT("blackjack")){const int32 A=BJ(P.Cards),B=BJ(Record.Dealer);P.Outcome=P.Fold || A>21?-1:B>21 || A>B?1:A==B?0:-1;Payout=P.Outcome>0?20:P.Outcome==0?10:0;}
        else if(Record.Game==TEXT("dice")){const int32 A=Record.Results[2+I*2]+Record.Results[3+I*2],B=Record.Results[0]+Record.Results[1];P.Outcome=P.Fold?-1:A>B?1:A==B?0:-1;Payout=P.Outcome>0?20:P.Outcome==0?10:0;}
        else if(Record.Game==TEXT("roulette")){const int32 N=Record.Results[0],V=P.BetChoice;const bool Win=!P.Fold && (V<=36?N==V:N>0 && (V==37?Reds.Contains(N):V==38?!Reds.Contains(N):V==39?N%2==0:N%2==1));P.Outcome=Win?1:-1;Payout=Win?(V<=36?360:20):0;WheelResult=N;}
        else{if(P.Fold)P.Outcome=-1;Payout=P.Outcome>0?20:0;}
        P.LastPayout=Payout;P.Pending+=P.Reserved+Payout;P.Reserved=0;
        if(!P.Bot)if(auto C=Character(P.Id))
        {
            if(P.Outcome>0)if(auto Progress=APersonaProgression::Get(GetWorld()))Progress->RecordTableVictory(C,Record.Game);
            Claim(C);
        }
    }
    Record.Phase=4;Record.Message=TEXT("Результат");for(const auto& P:Record.Players)if(P.InRound && !P.Bot)Record.Message+=FString::Printf(TEXT("\nМесто %d · %s"),P.Seat+1,P.Outcome>0?TEXT("победа"):P.Outcome==0?TEXT("возврат"):TEXT("проигрыш"));Deadline=Time(GetWorld())+8;Animation=TEXT("PushChips");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::Finish()
{
    PresentationEnd=0;Record.DiceRollRemaining=0;Record.DiceOwner.Reset();Record.DiceRollRemaining=0;Record.DiceOwner.Reset();Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelFired=false;Record.DuelResponseRemaining=0;Record.DuelOwner.Reset();Record.DuelStep=Record.DuelLastShot=0;Executing.Reset();
    for(auto& P:Record.Players){if(auto C=Character(P.Id)){C->CasinoPeeking=false;C->ForceNetUpdate();}P.Ready=P.InRound=false;P.Cards.Reset();P.LastAction.Reset();P.LastActionSequence=0;P.Fold=P.Finished=false;}
    if(!IsPoker())Record.Players.RemoveAll([](const auto& P){return P.Bot;});for(auto& P:Record.Players){P.Spent=P.Contribution=0;P.AllIn=false;}Record.Phase=0;Record.Round.Reset();Record.Board.Reset();Record.Dealer.Reset();Record.Pot=0;Record.Revealed=false;Record.Message=TEXT("Выберите игру и подтвердите готовность");Deadline=0;Animation=TEXT("Idle");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::SyncPieces()
{
    if(!HasAuthority())return;
    for(int32 I=Pieces.Num()-1;I>=0;--I)if(!IsValid(Pieces[I]) || Pieces[I]->PieceRole==TEXT("Chip")){if(IsValid(Pieces[I]))Pieces[I]->Destroy();Pieces.RemoveAt(I);}
    TSet<APersonaCasinoPiece*> Kept;
    auto AddCard=[&](int32 Card,int32 Seat,int32 Index,const FVector& At,bool Public,const FString& CardOwner)
    {
        auto Existing=Pieces.FindByPredicate([&](auto It){return IsValid(It) && It->PieceRole==TEXT("Card") && It->Seat==Seat && It->Value==Index && It->PrivateFace==Card;});auto A=Existing?Existing->Get():Piece(TEXT("Card"),Seat,Index,At);if(!Existing){A->Start=GetActorTransform().InverseTransformPosition(Dealer->GetSocketLocation(TEXT("hand_r")));A->Started=Time(GetWorld());}A->SetActorRelativeLocation(At);A->OwnerId=CardOwner;A->PrivateFace=Card;A->PublicFace=Public?Card:-1;if(auto C=Character(CardOwner))A->SetOwner(C->GetController());Kept.Add(A);A->ForceNetUpdate();
    };
    for(const auto& P:Record.Players)if(P.InRound)
    {
        const FVector Centre=CardPoint(P.Seat);const auto Rotation=Facing(P.Seat);
        for(int32 I=0;I<P.Cards.Num();++I)AddCard(P.Cards[I],P.Seat,I,(P.Fold?FVector(0,-62,82.7f):Centre+FVector(0,0,(P.Selection&(1<<I))?1.f:0.f))+Rotation.RotateVector(FVector((I-(P.Cards.Num()-1)*.5)*9,0,0)),Record.Revealed && !P.Fold,P.Id);
    }
    if(Record.Game==TEXT("blackjack"))for(int32 I=0;I<Record.Dealer.Num();++I)AddCard(Record.Dealer[I],-1,I,FVector((I-1)*8,-45,82.2f),Record.Revealed || I==0,TEXT("HOUSE"));
    if(Record.Game==TEXT("holdem") && Record.Board.Num()==5)for(int32 I=0;I<(Record.Revealed?5:Record.Street==0?0:Record.Street==1?3:Record.Street==2?4:5);++I)AddCard(Record.Board[I],-1,I,FVector((I-2)*9,0,82.2f),true,TEXT("BOARD"));
    TSet<APersonaCasinoPiece*> Dice;
    if(Record.Game==TEXT("dice") && Record.Phase>=2)
    for(int32 I=0;I<Record.Results.Num();++I){const bool House=I<2;const int32 PlayerIndex=(I-2)/2;if(House?!Record.Revealed:!Record.Players.IsValidIndex(PlayerIndex) || !Record.Players[PlayerIndex].InRound || (!Record.Players[PlayerIndex].Finished || Record.Players[PlayerIndex].Fold))continue;
        const int32 Seat=House?-1:Record.Players[PlayerIndex].Seat,Index=House?I:(I-2)%2;
        const FVector At=House?FVector((I-.5f)*7,-32,82.2f):CardPoint(Seat)+Facing(Seat).RotateVector(FVector((Index-.5f)*7,0,0));
        auto Existing=Pieces.FindByPredicate([&](auto It){return IsValid(It) && It->PieceRole==TEXT("Die") && It->Seat==Seat && It->Amount==Index;});auto Die=Existing?Existing->Get():Piece(TEXT("Die"),Seat,Record.Results[I],At);if(!Existing)Die->Started=Time(GetWorld())-(House && Record.Phase==3?0.f:!House && Record.Phase==2 && Record.DiceOwner==Record.Players[PlayerIndex].Id && Record.DiceRollRemaining>0?(Assets()?Assets()->DiceRollSeconds:3.f)-Record.DiceRollRemaining:10.f);Die->Amount=Index;Die->Value=Record.Results[I];Dice.Add(Die);Die->ForceNetUpdate();
    }
    for(int32 I=Pieces.Num()-1;I>=0;--I)if(Pieces[I]->PieceRole==TEXT("Die") && !Dice.Contains(Pieces[I])){Pieces[I]->Destroy();Pieces.RemoveAt(I);}
    for(int32 I=Pieces.Num()-1;I>=0;--I)if(Pieces[I]->PieceRole==TEXT("Card") && !Kept.Contains(Pieces[I])){Pieces[I]->Destroy();Pieces.RemoveAt(I);}SyncTableObjects();
}

void APersonaCasinoTable::ResetRound()
{
    if(!HasAuthority())return;
    Record.DiceRollRemaining=0;Record.DiceOwner.Reset();Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelFired=false;Record.DuelResponseRemaining=0;Record.DuelOwner.Reset();Record.DuelStep=Record.DuelLastShot=0;Executing.Reset();
    for(auto& P:Record.Players)
    {
        P.Pending+=P.Reserved+(!Record.Settled?P.Spent:0);P.Reserved=P.Spent=P.Contribution=0;P.Ready=P.InRound=P.Fold=P.Finished=false;P.Cards.Reset();P.LastAction.Reset();P.LastActionSequence=0;P.ExecutionLeft=0;
        if(!P.Bot)if(auto C=Character(P.Id))Claim(C);
    }
    if(!IsPoker())Record.Players.RemoveAll([](const auto& P){return P.Bot;});for(auto& P:Record.Players){P.Spent=P.Contribution=0;P.AllIn=false;}Record.Phase=0;Record.Round.Reset();Record.Board.Reset();Record.Dealer.Reset();Record.Deck.Reset();Record.Results.Reset();Record.Pot=0;Record.Settled=true;Record.Revealed=false;Record.Message=TEXT("Тестовый сброс · зарезервированные фишки возвращены");Deadline=0;Animation=TEXT("Idle");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}

