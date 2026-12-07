#pragma once
#include "CoreMinimal.h"
#include "PersonaCasinoState.generated.h"

USTRUCT()
struct FPersonaCasinoParticipant
{
    GENERATED_BODY()
    UPROPERTY() FString Id;
    UPROPERTY() FString Name;
    UPROPERTY() int32 Seat=0;
    UPROPERTY() bool Bot=false;
    UPROPERTY() bool Ready=false;
    UPROPERTY() bool WantsNext=false;
    UPROPERTY() FString LastAction;
    UPROPERTY() int32 LastActionSequence=0;
    UPROPERTY() int32 LastPayout=0;
    UPROPERTY() bool Seated=false;
    UPROPERTY() int32 LastReadyRequest=-1;
    UPROPERTY() bool InRound=false;
    UPROPERTY() bool Fold=false;
    UPROPERTY() bool Acted=false;
    UPROPERTY() bool Finished=false;
    UPROPERTY() bool AllIn=false;
    UPROPERTY() int32 ActedBet=0;
    UPROPERTY() int32 BuyIn=100;
    UPROPERTY() int64 LastRequest=0;
    UPROPERTY() int32 Reserved=0;
    UPROPERTY() int32 Spent=0;
    UPROPERTY() int32 Contribution=0;
    UPROPERTY() int32 Pending=0;
    UPROPERTY() int32 Selection=0;
    UPROPERTY() int32 BetChoice=37;
    UPROPERTY() int32 Outcome=0;
    UPROPERTY() float ExecutionLeft=0;
    UPROPERTY() TArray<int32> Cards;
};
USTRUCT()
struct FPersonaCasinoTableRecord
{
    GENERATED_BODY()
    UPROPERTY() int32 Table=0;
    UPROPERTY() int32 Format=0;
    UPROPERTY() bool ModeChosen=false;
    UPROPERTY() float PresentationRemaining=0;
    UPROPERTY() FString Round;
    UPROPERTY() FName Game=TEXT("draw");
    UPROPERTY() int32 Phase=0; // lobby, dealing, actions, reveal, settlement
    UPROPERTY() int32 Revision=0;
    UPROPERTY() TArray<FPersonaCasinoParticipant> Players;
    UPROPERTY() TArray<int32> Deck;
    UPROPERTY() TArray<int32> Dealer;
    UPROPERTY() TArray<int32> Board;
    UPROPERTY() TArray<int32> Results;
    UPROPERTY() int32 Cursor=0;
    UPROPERTY() int32 DealCount=0;
    UPROPERTY() int32 Street=0;
    UPROPERTY() int32 Turn=0;
    UPROPERTY() int32 CurrentBet=0;
    UPROPERTY() int32 Raises=0;
    UPROPERTY() int32 LastFullRaise=10;
    UPROPERTY() int32 Button=-1;
    UPROPERTY() int32 Pot=0;
    UPROPERTY() int32 DuelStep=0;
    UPROPERTY() float DuelResponseRemaining=0;
    UPROPERTY() float DiceRollRemaining=0;
    UPROPERTY() FString DiceOwner;
    UPROPERTY() int32 DuelStage=0;
    UPROPERTY() float DuelStageRemaining=0;
    UPROPERTY() int32 DuelPending=0;
    UPROPERTY() bool DuelFired=false;
    UPROPERTY() FVector DuelAim=FVector::ForwardVector;
    UPROPERTY() FString DuelOwner;
    UPROPERTY() int32 DuelLastShot=0; // 1 player blank, 2 dealer blank, 3 dealer loses, 4 player loses
    UPROPERTY() int32 Danger=0;
    UPROPERTY() float Remaining=0;
    UPROPERTY() bool Settled=false;
    UPROPERTY() bool Revealed=false;
    UPROPERTY() FString Message;
};
USTRUCT()
struct FPersonaCasinoRefund
{
    GENERATED_BODY()
    UPROPERTY() FString Transaction;
    UPROPERTY() FString Owner;
    UPROPERTY() int32 Amount=0;
};
USTRUCT()
struct FPersonaCasinoVisibleSeat
{
    GENERATED_BODY()
    UPROPERTY() FString Id;
    UPROPERTY() FString Name;
    UPROPERTY() FString LastAction;
    UPROPERTY() int32 LastActionSequence=0;
    UPROPERTY() int32 Seat=0;
    UPROPERTY() bool Ready=false;
    UPROPERTY() bool Seated=false;
    UPROPERTY() bool InRound=false;
    UPROPERTY() bool Fold=false;
    UPROPERTY() int32 Bet=0;
    UPROPERTY() int32 Pending=0;
    UPROPERTY() int32 Outcome=0;
    UPROPERTY() int32 Cards=0;
    UPROPERTY() int32 Stack=0;
    UPROPERTY() int32 Contribution=0;
    UPROPERTY() bool AllIn=false;
};
