#include "PersonaHub.h"
#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaAI.h"
#include "PersonaLoot.h"
#include "PersonaSave.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"

bool UPersonaInteraction::TryBuild()
{
    if(!Held || !Held->Definition || Held->Definition->AssemblyPart==0)return false;
    ServerBuild(BuildYaw);return true;
}
void UPersonaInteraction::ServerBuild_Implementation(float Yaw)
{if(auto P=APersonaProgression::Get(GetWorld()))P->Install(Cast<APersonaCharacter>(GetOwner()),Yaw);}
void APersonaTrialDirector::StartScenario()
{
    Run.Phase=Run.TrialId==TEXT("Construction")?EPersonaTrialPhase::Construction:EPersonaTrialPhase::Casino;
    Run.Floor=0;Run.FloorSpawned=false;Run.Guards.Reset();Run.ObjectiveItem.Reset();PhaseEnd=0;UpdateScenario();
    GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();ForceNetUpdate();
}
void APersonaTrialDirector::UpdateScenario()
{
    if(!HasAuthority() || !ArenaReady())return;
    int32 Alive=0,Lower=0;
    for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(!I->bNPC && !I->bOffline && InRun(*I) && I->IsAlive()){++Alive;if(!I->bTransit && FVector::DistSquared(I->GetActorLocation(),LiftBottom+FVector(0,0,900))<FMath::Square(8000.f))++Lower;}
    if(!Alive){FinishRun(false);return;}
    if(Run.Rewarded && Lower==0 && Run.Lift==EPersonaLiftPhase::Hub){
        if(auto P=APersonaProgression::Get(GetWorld());P && Run.TrialId==TEXT("Casino") && !(P->Delivered&2) && !P->State.RewardItem.IsEmpty()){P->State.RewardOwner.Reset();P->State.RewardItem.Reset();P->CasinoWins=0;}
        FinishRun(true);return;
    }
    if(Run.TrialId!=TEXT("Construction"))return;
    const FVector Offset(0,-2000,-12600);
    // Reapply gate state after a streamed map or saved run has loaded.
    for(TActorIterator<AActor> I(GetWorld());I;++I)for(int32 F=0;F<4;++F)if(I->Tags.Contains(FName(*FString::Printf(TEXT("ConstructionGate%d"),F)))){const bool Closed=Run.Floor<=F;I->SetActorHiddenInGame(!Closed);I->SetActorEnableCollision(Closed);}
    if(Run.Floor>=4)return;
    auto GM=GetWorld()->GetAuthGameMode<APersonaGameMode>();if(!GM || !GM->NPCClass)return;
    if(!Run.FloorSpawned){
        const int32 Count=2+Run.DifficultyPlayers;
        for(int32 J=Run.Guards.Num();J<Count;++J){
            FVector At;bool Found=false;FCollisionQueryParams Query(SCENE_QUERY_STAT(GuardSpawn),false);
            for(int32 K=0;K<48 && !Found;++K){const int32 Cell=(K+J*7)%48;const FVector Probe=Offset+FVector(-840+(Cell%8)*240,-540+(Cell/8)*210,Run.Floor*360+45);FHitResult Floor;
                if(!GetWorld()->LineTraceSingleByChannel(Floor,Probe,Probe-FVector(0,0,85),ECC_Visibility,Query) || Floor.ImpactNormal.Z<.9f)continue;
                At=Floor.ImpactPoint+FVector(0,0,94);Found=!GetWorld()->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(37,91),Query);
            }
            if(!Found)break;
            FActorSpawnParameters Params;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
            auto C=GetWorld()->SpawnActor<APersonaCharacter>(GM->NPCClass,At,FRotator(0,-90,0),Params);if(!C)break;C->PersistentId=Run.Id+FString::Printf(TEXT("_guard_%d_%d"),Run.Floor,J);C->Tags.Add(TEXT("ConstructionGuard"));C->DamageScale=.24f;Run.Guards.Add(C->PersistentId);
            FPersonaInventoryRecord Gun;Gun.Definition=TEXT("/Game/Persona/Items/DA_Shotgun.DA_Shotgun");Gun.Weapon.Tube=6;Gun.Weapon.Chamber=EPersonaChamber::Live;if(auto P=UPersonaLoot::Spawn(GetWorld(),Gun,C->GetActorTransform()))C->Interaction->Store(P);
            FPersonaInventoryRecord Ammo;Ammo.Definition=TEXT("/Game/Persona/Items/DA_Ammo12GA.DA_Ammo12GA");Ammo.Quantity=18;if(auto P=UPersonaLoot::Spawn(GetWorld(),Ammo,C->GetActorTransform()))C->Interaction->Store(P);
            if(auto AI=Cast<APersonaAIController>(C->Controller))AI->AlertAt(Offset+FVector(0,-600,Run.Floor*360+95));
        }
        Run.FloorSpawned=Run.Guards.Num()==Count;ForceNetUpdate();
    }
    RemainingNPC=0;for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(Run.Guards.Contains(I->PersistentId)){
        if(I->IsAlive())++RemainingNPC;
        // Restored armed guards recover their role from the authoritative run IDs.
        I->Tags.AddUnique(TEXT("ConstructionGuard"));
        I->GuardFaction=Run.Id;I->bGuardTerritory=true;I->GuardCenter=Offset+FVector(0,0,Run.Floor*360+100);I->GuardExtent=FVector(1150,1000,165);
    }
    if(Run.FloorSpawned && !RemainingNPC){++Run.Floor;Run.FloorSpawned=false;Run.Guards.Reset();if(Run.Floor==4 && Run.ObjectiveItem.IsEmpty()){
        FPersonaInventoryRecord R;R.Definition=TEXT("/Game/Persona/Progression/DA_WB_1.DA_WB_1");if(auto P=UPersonaLoot::Spawn(GetWorld(),R,FTransform(Offset+FVector(-472,-345,1190))))Run.ObjectiveItem=P->PersistentItemId;
    }ForceNetUpdate();GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();}
}
