#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "GameFramework/GameStateBase.h"

namespace
{
float PokerTime(UWorld* W){return W->GetGameState()?W->GetGameState()->GetServerWorldTimeSeconds():W->GetTimeSeconds();}
int32 Ring(int32 Seat){const TArray<int32> Order={0,1,3,4,2};return Order.IndexOfByKey(Seat);}
}
bool APersonaCasinoTable::IsPoker() const{return Record.Game==TEXT("draw") || Record.Game==TEXT("holdem");}
int32 APersonaCasinoTable::ButtonIndex() const{return Record.Players.IndexOfByPredicate([&](const auto& P){return P.InRound && P.Seat==Record.Button;});}
int32 APersonaCasinoTable::MinimumRaise() const{return Record.CurrentBet+Record.LastFullRaise;}
bool APersonaCasinoTable::CanRaise(const FPersonaCasinoParticipant& P) const
{return !P.Fold && !P.AllIn && (!P.Acted || Record.CurrentBet-P.ActedBet>=Record.LastFullRaise);}
void APersonaCasinoTable::StartPoker()
{
    Record.Players.StableSort([](const auto& A,const auto& B){return Ring(A.Seat)<Ring(B.Seat);});
    int32 Live=0;for(auto& P:Record.Players){P.InRound=!P.Bot && P.Ready && P.Seated && P.Reserved>0;Live+=P.InRound;P.Spent=P.Contribution=P.Selection=0;P.Fold=P.Acted=P.Finished=P.AllIn=false;P.ActedBet=0;P.Cards.Reset();P.Outcome=P.LastPayout=0;P.LastAction.Reset();P.WantsNext=false;}
    if(!Live){Deadline=0;Save();return;}
    if(Live==1)
    {
        auto Bot=Record.Players.FindByPredicate([](const auto& P){return P.Bot;});
        if(!Bot){FPersonaCasinoParticipant P;P.Id=TEXT("HOUSE");P.Name=TEXT("Соперник");P.Seat=4;P.Bot=true;P.BuyIn=Record.Players.FindByPredicate([](const auto& X){return X.InRound;})->BuyIn;P.Reserved=P.BuyIn;Record.Players.Add(P);}
        Bot=Record.Players.FindByPredicate([](const auto& P){return P.Bot;});if(!Bot->Reserved)Bot->Reserved=Bot->BuyIn;Bot->InRound=Bot->Ready=Bot->Seated=true;
    }
    else Record.Players.RemoveAll([](const auto& P){return P.Bot;});
    Record.Players.StableSort([](const auto& A,const auto& B){return Ring(A.Seat)<Ring(B.Seat);});
    int32 Next=INDEX_NONE;for(const auto& P:Record.Players)if(P.InRound && Ring(P.Seat)>Ring(Record.Button)){Next=P.Seat;break;}
    if(Next<0)Next=Record.Players.FindByPredicate([](const auto& P){return P.InRound;})->Seat;Record.Button=Next;
    Record.Round=FGuid::NewGuid().ToString();Record.Format=2;Record.Phase=1;Record.Settled=Record.Revealed=false;Record.Deck.Reset();Record.Dealer.Reset();Record.Board.Reset();Record.Results.Reset();Record.Cursor=Record.DealCount=Record.Street=Record.Pot=Record.DuelStep=0;Record.LastFullRaise=10;Record.CurrentBet=0;
    FRandomStream Random(FMath::Rand());for(int32 I=0;I<52;++I)Record.Deck.Add(I);for(int32 I=51;I>0;--I)Record.Deck.Swap(I,Random.RandRange(0,I));
    Record.Message=TEXT("Дилер перемешивает колоду");Deadline=PokerTime(GetWorld())+.8f;Animation=TEXT("Shuffle");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::BetAction(int32 Index,FName Op,int32 Amount)
{
    if(!Record.Players.IsValidIndex(Index))return;auto& P=Record.Players[Index];
    if(P.Fold || P.AllIn || !P.InRound)return;const int32 DueBefore=FMath::Max(0,Record.CurrentBet-P.Contribution);
    if(Op==TEXT("fold"))P.Fold=true;
    else if(Op==TEXT("call") || Op==TEXT("raise"))
    {
        int32 Pay=0;
        if(Op==TEXT("raise"))
        {
            const int32 Maximum=P.Contribution+P.Reserved;
            if(!CanRaise(P) || Amount<=Record.CurrentBet || Amount>Maximum || (Amount<MinimumRaise() && Amount!=Maximum))return;
            Pay=Amount-P.Contribution;const int32 Raise=Amount-Record.CurrentBet;
            if(Raise>=Record.LastFullRaise)Record.LastFullRaise=Raise;
            Record.CurrentBet=Amount;
        }
        else Pay=FMath::Min(P.Reserved,FMath::Max(0,Record.CurrentBet-P.Contribution));
        P.Reserved-=Pay;P.Spent+=Pay;P.Contribution+=Pay;Record.Pot+=Pay;P.AllIn=P.Reserved==0;
    }else return;
    P.LastAction=Op==TEXT("fold")?TEXT("Пас"):Op==TEXT("raise")?FString::Printf(TEXT("Повысил до %d"),Amount):DueBefore?FString::Printf(TEXT("Уравнял до %d"),P.Contribution):TEXT("Чек");++P.LastActionSequence;
    P.Acted=true;P.ActedBet=Record.CurrentBet;++Record.Revision;PokerTurn();SyncPieces();Save();
}
void APersonaCasinoTable::PokerTurn()
{
    int32 Live=0,CanBet=0;for(const auto& P:Record.Players)if(P.InRound && !P.Fold){++Live;CanBet+=!P.AllIn;}
    if(Live<=1){Showdown();return;}
    if(Record.Phase==5)
    {
        for(int32 N=1;N<=Record.Players.Num();++N){const int32 I=(Record.Turn+N+Record.Players.Num())%Record.Players.Num();const auto& P=Record.Players[I];if(P.InRound && !P.Fold && !P.Finished){Record.Turn=I;Deadline=PokerTime(GetWorld())+(P.Bot?1.5f:60.f);Record.Message=P.Bot?TEXT("Соперник выбирает карты для обмена"):TEXT("Выберите карты для обмена или оставьте все пять");return;}}
        Record.Phase=2;Record.Street=1;Record.CurrentBet=0;Record.LastFullRaise=10;for(auto& P:Record.Players){P.Contribution=P.ActedBet=0;P.Acted=P.Finished=false;}Record.Turn=ButtonIndex();
    }
    for(int32 N=1;N<=Record.Players.Num();++N)
    {
        const int32 I=(Record.Turn+N+Record.Players.Num())%Record.Players.Num();const auto& P=Record.Players[I];
        const bool Needs=P.Contribution<Record.CurrentBet || (!P.Acted && CanBet>1);
        if(P.InRound && !P.Fold && !P.AllIn && Needs){Record.Turn=I;Deadline=PokerTime(GetWorld())+(P.Bot?1.5f:60.f);Record.Message=P.Bot?TEXT("Ход соперника"):FString::Printf(TEXT("Ход: %s"),*P.Name);return;}
    }
    int32 Highest=0,Second=0,Leader=INDEX_NONE;
    for(int32 I=0;I<Record.Players.Num();++I)if(Record.Players[I].InRound){const int32 Bet=Record.Players[I].Contribution;if(Bet>Highest){Second=Highest;Highest=Bet;Leader=I;}else Second=FMath::Max(Second,Bet);}
    if(Leader!=INDEX_NONE && Highest>Second){auto& P=Record.Players[Leader];const int32 Refund=Highest-Second;P.Reserved+=Refund;P.Spent-=Refund;P.Contribution-=Refund;P.AllIn=P.Reserved==0;Record.Pot-=Refund;Record.CurrentBet=Second;}
    if(Record.Game==TEXT("draw"))
    {
        if(Record.Street==0){Record.Phase=5;for(auto& P:Record.Players)P.Finished=false;Record.Turn=ButtonIndex();PokerTurn();return;}
        Showdown();return;
    }
    if(Record.Street>=3){Showdown();return;}
    ++Record.Street;Record.CurrentBet=0;Record.LastFullRaise=10;for(auto& P:Record.Players){P.Contribution=P.ActedBet=0;P.Acted=false;}Record.Turn=ButtonIndex();Animation=TEXT("Deal");++AnimationRevision;PokerTurn();
}
void APersonaCasinoTable::ResolvePoker()
{
    const auto Payouts=PokerPayouts(Record);Record.Message=TEXT("Результат");
    TArray<int32> Levels;for(const auto& P:Record.Players)if(P.InRound && P.Spent>0)Levels.AddUnique(P.Spent);Levels.Sort();int32 Previous=0,Bank=0;
    for(int32 Level:Levels){int32 Contributors=0;for(const auto& P:Record.Players)Contributors+=P.InRound && P.Spent>=Level;const int32 Amount=(Level-Previous)*Contributors;Previous=Level;if(Contributors==1)Record.Message+=FString::Printf(TEXT(" · возврат неуравненных: %d"),Amount);else {++Bank;Record.Message+=FString::Printf(TEXT(" · %s %d: %d"),Bank==1?TEXT("основной банк"):TEXT("побочный банк"),Bank,Amount);}}
    for(int32 I=0;I<Record.Players.Num();++I)
    {
        auto& P=Record.Players[I];if(!P.InRound)continue;Record.Message+=FString::Printf(TEXT("\n%s: вклад %d, выплата %d"),*P.Name,P.Spent,Payouts[I]);P.LastPayout=Payouts[I];P.Reserved+=Payouts[I];P.Outcome=Payouts[I]>P.Spent?1:Payouts[I]==P.Spent?0:-1;
        if(!P.Bot)if(auto C=Character(P.Id)){if(P.Outcome>0)if(auto Progress=APersonaProgression::Get(GetWorld()))Progress->RecordTableVictory(C,Record.Game);if(!P.Seated){P.Pending+=P.Reserved;P.Reserved=0;Claim(C);}}
    }
    Record.Phase=4;Deadline=PokerTime(GetWorld())+8;Animation=TEXT("PushChips");++AnimationRevision;++Record.Revision;SyncPieces();Save();
}

TArray<int32> APersonaCasinoTable::PokerPayouts(const FPersonaCasinoTableRecord& Hand)
{
    TArray<int32> Levels;for(const auto& P:Hand.Players)if(P.InRound && P.Spent>0)Levels.AddUnique(P.Spent);Levels.Sort();
    TArray<int32> Payouts;Payouts.SetNumZeroed(Hand.Players.Num());int32 Previous=0;
    for(int32 Level:Levels)
    {
        TArray<int32> Contributors,Eligible;for(int32 I=0;I<Hand.Players.Num();++I){const auto& P=Hand.Players[I];if(P.InRound && P.Spent>=Level){Contributors.Add(I);if(!P.Fold)Eligible.Add(I);}}
        const int32 Amount=(Level-Previous)*Contributors.Num();Previous=Level;
        if(Contributors.Num()==1){Payouts[Contributors[0]]+=Amount;continue;}
        TArray<int32> Winners;int64 Best=-1;
        for(int32 I:Eligible){auto Cards=Hand.Players[I].Cards;if(Hand.Game==TEXT("holdem"))Cards.Append(Hand.Board);const int64 Score=APersonaProgression::PokerValue(Cards);if(Score>Best){Best=Score;Winners.Reset();}if(Score==Best)Winners.Add(I);}
        if(Winners.IsEmpty())continue;
        const int32 Button=Hand.Players.IndexOfByPredicate([&](const auto& P){return P.InRound && P.Seat==Hand.Button;});Winners.Sort([&](int32 A,int32 B){return (A-Button-1+Hand.Players.Num())%Hand.Players.Num()<(B-Button-1+Hand.Players.Num())%Hand.Players.Num();});
        int32 Remainder=Amount%Winners.Num();for(int32 I:Winners)Payouts[I]+=Amount/Winners.Num()+(Remainder-->0?1:0);

    }
    return Payouts;
}
