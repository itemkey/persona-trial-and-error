#if WITH_DEV_AUTOMATION_TESTS
#include "PersonaProgression.h"
#include "PersonaCasinoTables.h"
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPersonaPokerTest,"Persona.Progression.PokerRanking",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FPersonaPokerTest::RunTest(const FString& Parameters)
{
    auto C=[](int32 R,int32 S){return S*13+R-2;};
    auto Score=[](TArray<int32> Cards){return APersonaProgression::PokerValue(Cards);};
    const int64 Royal=Score({C(10,0),C(11,0),C(12,0),C(13,0),C(14,0)});
    const int64 Quads=Score({C(14,0),C(14,1),C(14,2),C(14,3),C(13,0)});
    const int64 Full=Score({C(2,0),C(2,1),C(2,2),C(14,0),C(14,1)});
    TestTrue(TEXT("Straight flush beats four aces"),Royal>Quads);
    TestTrue(TEXT("Quads beat full house"),Quads>Full);
    TestTrue(TEXT("Wheel is lower than six-high straight"),Score({C(14,0),C(2,1),C(3,2),C(4,3),C(5,0)})<Score({C(2,0),C(3,1),C(4,2),C(5,3),C(6,0)}));
    TestEqual(TEXT("Suit cannot break a poker tie"),Score({C(14,0),C(14,1),C(13,2),C(12,3),C(10,0)}),Score({C(14,2),C(14,3),C(13,0),C(12,1),C(10,2)}));
    TestEqual(TEXT("Holdem selects the best five of seven"),Score({C(2,1),C(3,2),C(10,0),C(11,0),C(12,0),C(13,0),C(14,0)}),Royal);
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPersonaPokerPotsTest,"Persona.Progression.NoLimitPots",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FPersonaPokerPotsTest::RunTest(const FString& Parameters)
{
    auto Card=[](int32 Rank,int32 Suit){return Suit*13+Rank-2;};
    FPersonaCasinoTableRecord H;H.Game=TEXT("draw");H.Button=0;
    auto Add=[&](int32 Seat,int32 Spent,TArray<int32> Cards,bool Fold=false){FPersonaCasinoParticipant P;P.Seat=Seat;P.InRound=true;P.Spent=Spent;P.Cards=Cards;P.Fold=Fold;H.Players.Add(P);};
    const TArray<int32> Royal={Card(10,0),Card(11,0),Card(12,0),Card(13,0),Card(14,0)};
    const TArray<int32> Quads={Card(14,0),Card(14,1),Card(14,2),Card(14,3),Card(13,0)};
    const TArray<int32> Pair={Card(2,0),Card(2,1),Card(9,2),Card(11,3),Card(13,1)};
    Add(0,50,Royal);Add(1,100,Quads);Add(3,200,Pair);
    auto P=APersonaCasinoTable::PokerPayouts(H);
    TestEqual(TEXT("Short-stack winner takes only main pot"),P[0],150);
    TestEqual(TEXT("Second hand wins the side pot"),P[1],100);
    TestEqual(TEXT("Uncalled excess is returned"),P[2],100);
    TestEqual(TEXT("Every contributed chip is accounted for"),P[0]+P[1]+P[2],350);
    H.Players[0].Fold=true;P=APersonaCasinoTable::PokerPayouts(H);
    TestEqual(TEXT("Folded strongest cards cannot win"),P[0],0);
    TestEqual(TEXT("Folded money remains in the pot"),P[1],250);
    H.Players.Reset();Add(0,5,Quads);Add(1,5,Quads);Add(3,5,Pair);
    P=APersonaCasinoTable::PokerPayouts(H);
    TestEqual(TEXT("Odd chip goes first left of button"),P[1],8);
    TestEqual(TEXT("Other tied hand gets its share"),P[0],7);
    H.Game=TEXT("holdem");H.Board=Royal;H.Players[0].Cards={Card(2,1),Card(3,1)};H.Players[1].Cards={Card(4,1),Card(5,1)};H.Players[2].Cards={Card(6,1),Card(7,1)};
    P=APersonaCasinoTable::PokerPayouts(H);TestEqual(TEXT("Board plays as a three-way tie"),P[0],5);TestEqual(TEXT("Board tie conserves total"),P[0]+P[1]+P[2],15);
    auto Table=GetMutableDefault<APersonaCasinoTable>();const auto Saved=Table->Record;Table->Record.CurrentBet=100;Table->Record.LastFullRaise=60;
    TestEqual(TEXT("Minimum raise uses the last full raise"),Table->MinimumRaise(),160);
    FPersonaCasinoParticipant A;A.Acted=true;A.ActedBet=70;
    TestFalse(TEXT("Short all-in does not reopen betting"),Table->CanRaise(A));
    A.ActedBet=40;TestTrue(TEXT("Cumulative full increase reopens betting"),Table->CanRaise(A));
    A.Acted=false;TestTrue(TEXT("An unacted player may raise"),Table->CanRaise(A));A.AllIn=true;TestFalse(TEXT("An all-in player has no more betting actions"),Table->CanRaise(A));Table->Record=Saved;
    return true;
}
#endif
