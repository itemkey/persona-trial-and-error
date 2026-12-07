#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaWeapon.h"
#include "Engine/StaticMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"
#include "Animation/AnimSequence.h"
#include "Sound/SoundBase.h"

namespace {
float Now(UWorld* W){return W->GetGameState()->GetServerWorldTimeSeconds();}
bool OnDealer(const APersonaCasinoTable* T,const APersonaCharacter* C,FVector D){
    if(D.ContainsNaN() || D.SizeSquared()<.9f || D.SizeSquared()>1.1f)return false;
    const FVector Origin=C->GetPawnViewLocation(),Target=T->Dealer->GetComponentLocation()+FVector(0,0,120),Offset=Target-Origin;
    const float Along=FVector::DotProduct(Offset,D);return Along>0 && Along<600 && (Offset-D*Along).Size()<42;
}
}
void UPersonaInteraction::ServerTableDuelAim_Implementation(APersonaCasinoTable* T,FVector_NetQuantizeNormal D)
{if(T)T->AimDuel(Cast<APersonaCharacter>(GetOwner()),D);}
void UPersonaInteraction::ServerTableDuelFire_Implementation(APersonaCasinoTable* T,const FString& H,int32 R,int64 Q,FVector_NetQuantizeNormal D)
{if(T)T->FireDuel(Cast<APersonaCharacter>(GetOwner()),H,R,Q,D);}
void APersonaCasinoTable::AimDuel(APersonaCharacter* C,FVector D)
{
    if(!HasAuthority() || !C || C->CasinoTable!=this || !C->IsAlive() || Record.DuelStage!=2 || Record.DuelOwner!=C->PersistentId || D.ContainsNaN() || !D.Normalize())return;
    const FVector ToDealer=(Dealer->GetComponentLocation()+FVector(0,0,120)-C->GetPawnViewLocation()).GetSafeNormal();
    if(FVector::DotProduct(D,ToDealer)<-.1f)return;Record.DuelAim=D;DuelDirection=D;ForceNetUpdate();
}
void APersonaCasinoTable::FireDuel(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 Request,FVector D)
{
    if(!HasAuthority() || !C || C->CasinoTable!=this || !C->IsAlive())return;auto P=Player(C->PersistentId);if(!P)return;
    if(Request<=P->LastRequest){SendView(C);return;}P->LastRequest=Request;
    if(Record.Game!=TEXT("russian") || Record.Phase!=2 || Record.DuelStage!=2 || Record.DuelOwner!=P->Id || Hand!=Record.Round || InRevision!=Record.Revision){SendView(C,TEXT("Сейчас нельзя стрелять"));return;}
    if(!OnDealer(this,C,D)){SendView(C,TEXT("Наведитесь на дилера"));return;}
    Record.DuelAim=D;Record.DuelPending=Record.DuelStep++==Record.Danger?1:0;BeginDuelStage(3,Assets()?Assets()->DuelFireSeconds:.65f);SendView(C);
}
void APersonaCasinoTable::BeginDuelStage(int32 Stage,float Seconds)
{
    Record.DuelStage=Stage;Record.DuelStageRemaining=Seconds;Record.DuelFired=false;Deadline=Now(GetWorld())+Seconds;
    ++Record.Revision;SyncPieces();Save();
}
void APersonaCasinoTable::CompleteDuelTurn()
{
    if(auto P=Player(Record.DuelOwner)){P->Finished=true;P->Outcome=Record.DuelPending>0?1:-1;P->LastAction=P->Outcome>0?TEXT("Попадание"):TEXT("Проигрыш");}
    Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelOwner.Reset();Record.DuelStep=0;NextTurn();++Record.Revision;SyncPieces();Save();
}
bool APersonaCasinoTable::HasDuelWeapon(const APersonaCharacter* C) const
{return C && C->CasinoTable==this && C->PersistentId==DuelActiveOwner && DuelStage>=1 && DuelStage<=4;}
FTransform APersonaCasinoTable::DuelWeaponPose() const
{
    auto A=Assets();const auto C=Character(DuelActiveOwner);int32 Seat=TurnSeat;
    for(const auto& P:VisiblePlayers)if(P.Id==DuelActiveOwner)Seat=P.Seat;Seat=FMath::Clamp(Seat,0,3);
    const FVector Grip=A?A->DuelGunGrip:FVector(0,4.5f,2.5f);
    auto Supported=[&](FRotator Relative,FVector Position){const auto Rotation=GetActorQuat()*Relative.Quaternion();if(A)if(auto Gun=A->Props.FindRef(TEXT("DuelGun")))Position.Z=82.2f-Gun->GetBoundingBox().TransformBy(FTransform(Rotation)).Min.Z+.15f;return FTransform(Rotation,GetActorTransform().TransformPosition(Position));};
    const FTransform PlayerRest=Supported(FRotator(90,Facing(Seat).Yaw,0),CardPoint(Seat)+FVector(22,0,1.3f));
    const FTransform DealerRest=Supported(FRotator(90,180,0),FVector(-20,-55,83.5f));
    // A blank is tossed across the felt to the dealer's reach, then tossed back.
    // Neither character stretches an arm across the entire table.
    const FTransform Rest=DuelStage==5 || (DuelStage==4 && !DuelHit)?DealerRest:PlayerRest;
    if(!C || DuelStage==0)return Rest;
    const bool House=DuelStage>=5;FVector View=FVector(DuelDirection).GetSafeNormal();
    if(!House && DuelStage==2 && C->IsLocallyControlled() && C->Interaction->CasinoPanel)View=C->Interaction->CasinoPanel->TableAimDirection();
    if(View.IsNearlyZero())View=(Dealer->GetComponentLocation()+FVector(0,0,120)-C->GetPawnViewLocation()).GetSafeNormal();
    FVector Hand=House?Dealer->GetSocketLocation(TEXT("hand_r")):C->GetPawnViewLocation()+View*38+C->GetActorRightVector()*17-FVector(0,0,25);
    const float TargetDistance=FMath::Clamp(FVector::DotProduct(Dealer->GetComponentLocation()+FVector(0,0,120)-C->GetPawnViewLocation(),View),100.f,500.f);
    const FVector Target=House?C->GetActorLocation()+FVector(0,0,45):C->GetPawnViewLocation()+View*TargetDistance;
    const FVector D=(Target-Hand).GetSafeNormal();if(House)Hand+=D*6+FVector(0,0,7);
    const FQuat Rotation=FRotationMatrix::MakeFromYZ(-D,FVector::UpVector).ToQuat();
    const float Seconds=DuelStage==1 || DuelStage==5?(A?A->DuelPickupSeconds:1.1f):DuelStage==4 || DuelStage==8?(A?A->DuelReturnSeconds:1.f):DuelStage==3 || DuelStage==7?(A?A->DuelFireSeconds:.65f):1.f;
    const float T=FMath::Clamp(1-(DuelStageEnd-Now(GetWorld()))/Seconds,0.f,1.f);
    if(DuelStage==3 || DuelStage==7)Hand-=D*(FMath::Sin(T*PI)*4);
    const FTransform Held(Rotation,Hand-Rotation.RotateVector(Grip));
    if(DuelStage==1 || DuelStage==5){const float Alpha=FMath::SmoothStep(0.f,1.f,FMath::Clamp((T-.35f)/.65f,0.f,1.f));return FTransform(FQuat::Slerp(Rest.GetRotation(),Held.GetRotation(),Alpha),FMath::Lerp(Rest.GetLocation(),Held.GetLocation(),Alpha)+FVector(0,0,FMath::Sin(Alpha*PI)*7));}
    if(DuelStage==4 || DuelStage==8){const float Alpha=FMath::SmoothStep(0.f,1.f,T);return FTransform(FQuat::Slerp(Held.GetRotation(),Rest.GetRotation(),Alpha),FMath::Lerp(Held.GetLocation(),Rest.GetLocation(),Alpha)+FVector(0,0,FMath::Sin(T*PI)*12));}
    return Held;
}
void APersonaCasinoTable::TickDuel(float Delta)
{
    if(Game!=TEXT("russian"))return;auto A=Assets();
    if(HasAuthority() && Record.DuelStage>0){
        Record.DuelStageRemaining=FMath::Max(0.f,Record.DuelStageRemaining-Delta);
        if((Record.DuelStage==3 || Record.DuelStage==7) && !Record.DuelFired && Record.DuelStageRemaining<=.4f){
            Record.DuelFired=true;Record.DuelLastShot=Record.DuelStage==3?(Record.DuelPending>0?3:1):(Record.DuelPending<0?4:2);DuelHit=Record.DuelPending!=0;++DuelShotRevision;
            if(auto P=Player(Record.DuelOwner)){P->LastAction=DuelHit?TEXT("Выстрел"):TEXT("Осечка");++P->LastActionSequence;if(Record.DuelStage==7 && Record.DuelPending<0){P->Outcome=-1;P->ExecutionLeft=.6f;}}
            ++Record.Revision;Save();
        }
        if(Record.DuelStageRemaining<=0)switch(Record.DuelStage){
            case 1:BeginDuelStage(2,60);break;
            case 2:Record.DuelPending=-2;BeginDuelStage(5,A?A->DuelPickupSeconds:1.1f);break;
            case 3:BeginDuelStage(4,A?A->DuelReturnSeconds:1);break;
            case 4:if(Record.DuelPending>0)CompleteDuelTurn();else BeginDuelStage(5,A?A->DuelPickupSeconds:1.1f);break;
            case 5:BeginDuelStage(6,A?A->DuelHoldSeconds:1.8f);break;
            case 6:Record.DuelPending=Record.DuelPending==-2?-1:Record.DuelStep++==Record.Danger?-1:0;BeginDuelStage(7,A?A->DuelFireSeconds:.65f);break;
            case 7:BeginDuelStage(8,A?A->DuelReturnSeconds:1);break;
            case 8:if(Record.DuelPending<0)CompleteDuelTurn();else {Record.DuelStage=0;Record.DuelStageRemaining=0;Record.DuelLastShot=2;Deadline=Now(GetWorld())+60;++Record.Revision;SyncPieces();Save();}break;
        }
    }
    // Presentation follows the replicated server stage, never a second local game.
    if(VisualDuelStage!=DuelStage){VisualDuelStage=DuelStage;
        const TCHAR* Name=DuelStage==5?TEXT("DealerDuelPickup"):DuelStage==6?TEXT("DealerDuelAim"):DuelStage==7?TEXT("DealerDuelFire"):DuelStage==8?TEXT("DealerDuelReturn"):TEXT("Idle");
        if(A)if(auto Clip=A->Animations.FindRef(Name)){Dealer->PlayAnimation(Clip,DuelStage==0 || DuelStage==6);if(DuelStage!=0 && DuelStage!=6){const float Duration=DuelStage==5?A->DuelPickupSeconds:DuelStage==8?A->DuelReturnSeconds:A->DuelFireSeconds;Dealer->SetPlayRate(Clip->GetPlayLength()/Duration);}}
    }
    if(VisualDuelShot!=DuelShotRevision){if(VisualDuelShot>=0 && DuelShotRevision>0){const FTransform Pose=DuelWeaponPose();const FVector Muzzle=Pose.TransformPosition(A?A->DuelGunMuzzle:FVector(0,-15.5f,7.3f));USoundBase* Sound=DuelHit?LoadObject<USoundBase>(nullptr,TEXT("/Game/Persona/Audio/ShotgunFire1.ShotgunFire1")):A?A->Sounds.FindRef(TEXT("Dry")).Get():nullptr;if(Sound)UGameplayStatics::PlaySoundAtLocation(this,Sound,Muzzle,.5f);if(DuelHit)APersonaFX::Play(GetWorld(),TEXT("Muzzle"),Muzzle,Pose.GetRotation().Rotator());}VisualDuelShot=DuelShotRevision;}
}
