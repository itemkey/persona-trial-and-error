#pragma once
#include "CoreMinimal.h"
#include "PersonaItemState.h"
#include "PersonaHeistState.generated.h"

USTRUCT()
struct FPersonaVehicleRecord
{
    GENERATED_BODY()
    UPROPERTY() FString Id;
    UPROPERTY() FString TrialRun;
    UPROPERTY() FTransform Transform;
    UPROPERTY() FVector Velocity=FVector::ZeroVector;
    UPROPERTY() FVector AngularVelocity=FVector::ZeroVector;
    UPROPERTY() TArray<FString> Seats;
    UPROPERTY() TArray<FPersonaInventoryRecord> Cargo;
    UPROPERTY() bool Owned=false;
    UPROPERTY() bool Locked=false;
    UPROPERTY() bool Engine=false;
    UPROPERTY() bool Handbrake=true;
    UPROPERTY() float RPM=0;
    UPROPERTY() int32 Gear=0;
    UPROPERTY() uint8 Doors=0;
    UPROPERTY() bool Trunk=false;
    UPROPERTY() bool LiftMounted=false;
    UPROPERTY() FTransform LiftRelative;
    UPROPERTY() float HackTurn=0;
    UPROPERTY() float HackStrain=0;
    UPROPERTY() float HackClock=0;
    UPROPERTY() int32 HackPhase=0;
    UPROPERTY() int32 HackStep=0;
    UPROPERTY() TArray<int32> HackSequence;
};
USTRUCT()
struct FPersonaHeistRecord
{
    GENERATED_BODY()
    UPROPERTY() uint8 Recon=0;
    UPROPERTY() FString RunId;
    UPROPERTY() bool Initialized=false;
    UPROPERTY() bool Alarm=false;
    UPROPERTY() bool Police=false;
    UPROPERTY() bool Cordon=false;
    UPROPERTY() bool Vault=false;
    UPROPERTY() bool Breached=false;
    UPROPERTY() bool CashSpawned=false;
    UPROPERTY() bool DynamiteSpawned=false;
    UPROPERTY() float Elapsed=0;
    UPROPERTY() float CallAt=0;
    UPROPERTY() float PoliceAt=0;
    UPROPERTY() float BlastAt=0;
    UPROPERTY() float Coercion=0;
    UPROPERTY() FString Coercer;
    UPROPERTY() int32 Employee=-1;
    UPROPERTY() bool TrainStopping=false;
    UPROPERTY() bool TrainStopped=false;
    UPROPERTY() bool TrainMissed=false;
    UPROPERTY() float StopTime=0;
    UPROPERTY() float StopX=0;
    UPROPERTY() int32 WinningBox=-1; // Private save data; never replicated to clients.
    UPROPERTY() TArray<int32> OpenedBoxes;
    UPROPERTY() TArray<FString> NPCs;
    UPROPERTY() FString CarId;
    UPROPERTY() FString DriverId;
    UPROPERTY() TArray<FString> AbortVotes;
    UPROPERTY() float TrainPosition=-65000;
};
