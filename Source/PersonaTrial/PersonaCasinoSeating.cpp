#include "PersonaCharacter.h"
#include "PersonaCasinoTables.h"
#include "PersonaProgression.h"
#include "PersonaMovement.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "Animation/AnimSequence.h"

void APersonaCharacter::OnRep_CasinoSeat()
{
    StopJumping();CasinoPeeking=false;
    CasinoGripPiece=nullptr;
    CastChecked<UPersonaMovement>(GetCharacterMovement())->SetExternalFrame(Vehicle || CasinoTable || CasinoCashier || bLiftDriven || bTransit);
    Interaction->CancelActions();bUseControllerRotationYaw=!CasinoTable;
    if(CasinoTable && CasinoTable->Seats.IsValidIndex(CasinoSeat))
    {
        GetCharacterMovement()->StopMovementImmediately();GetCharacterMovement()->DisableMovement();SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
        GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);GetMesh()->SetAllBodiesSimulatePhysics(false);GetMesh()->SetPhysicsBlendWeight(0);GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        AttachToComponent(CasinoTable->GetRootComponent(),FAttachmentTransformRules::KeepWorldTransform);
        const auto At=CasinoTable->Seats[CasinoSeat];SetActorRelativeLocation(At);SetActorRelativeRotation(FRotator(0,CasinoTable->Facing(CasinoSeat).Yaw-90,0));
        GetMesh()->SetRelativeLocation(FVector(0,0,-56));GetMesh()->SetOwnerNoSee(false);if(IsLocallyControlled())GetMesh()->HideBoneByName(TEXT("head"),EPhysBodyOp::PBO_None);
        GetMesh()->SetAnimationMode(EAnimationMode::AnimationBlueprint);GetMesh()->SetAnimInstanceClass(UPersonaAnimInstance::StaticClass());
        FirstPersonArms->SetVisibility(false);BaseEyeHeight=84;
        for(auto P:Interaction->Slots)if(P){P->bStowed=true;P->OnRep_Holder();}
        if(IsLocallyControlled() && Controller)CastChecked<APlayerController>(Controller)->SetControlRotation(CasinoTable->SeatView(CasinoSeat).Rotator());
    }
    else
    {
        if(Interaction->CasinoPanel && Interaction->CasinoPanel->RoundId.StartsWith(TEXT("table:")))Interaction->CasinoPanel->Close();
        DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);GetMesh()->UnHideBoneByName(TEXT("head"));GetMesh()->SetOwnerNoSee(!bNPC);GetMesh()->SetRelativeLocation(FVector(0,0,-90));GetMesh()->SetAnimationMode(EAnimationMode::AnimationBlueprint);BaseEyeHeight=68;
        if(IsAlive()){GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);GetCharacterMovement()->SetMovementMode(MOVE_Walking);}
        if(HasAuthority())Interaction->RefreshEquipped();
    }
}

void APersonaCharacter::OnRep_Cashier()
{
    StopJumping();Interaction->CancelActions();
    CastChecked<UPersonaMovement>(GetCharacterMovement())->SetExternalFrame(StationaryInteraction());
    if(CasinoCashier){GetCharacterMovement()->StopMovementImmediately();GetCharacterMovement()->DisableMovement();GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);SetActorLocation(CasinoCashier->GetActorTransform().TransformPosition(CasinoCashier->CustomerOffset),false,nullptr,ETeleportType::TeleportPhysics);}
    else if(IsAlive() && !CasinoTable && !Vehicle){GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);GetCharacterMovement()->SetMovementMode(MOVE_Walking);}
}
