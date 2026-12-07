#include "PersonaCharacter.h"
#include "PersonaHeistVehicle.h"
#include "PersonaFramework.h"
#include "PersonaProgression.h"
#include "PersonaMovement.h"
#include "PersonaWeapon.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"

void APersonaCharacter::OnRep_Vehicle()
{
    StopJumping();
    CastChecked<UPersonaMovement>(GetCharacterMovement())->SetExternalFrame(Vehicle || CasinoTable || bLiftDriven || bTransit);
    Interaction->CancelActions();
    bUseControllerRotationYaw=!Vehicle;
    if(Vehicle)
    {
        GetCharacterMovement()->StopMovementImmediately();GetCharacterMovement()->DisableMovement();GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
        AttachToComponent(Vehicle->GetMesh(),FAttachmentTransformRules::KeepWorldTransform);AddTickPrerequisiteActor(Vehicle);
        const auto SeatName=FName(*FString::Printf(TEXT("Seat%d"),VehicleSeat));
        SetActorRelativeLocation(Vehicle->Definition->Markers.FindRef(SeatName));SetActorRelativeRotation(FRotator::ZeroRotator);
        GetMesh()->SetAllBodiesSimulatePhysics(false);GetMesh()->SetPhysicsBlendWeight(0);
        GetMesh()->SetOwnerNoSee(false);
        if(IsLocallyControlled())GetMesh()->HideBoneByName(TEXT("head"),EPhysBodyOp::PBO_None);
        LastVehicleYaw=Vehicle->GetActorRotation().Yaw;
        BaseEyeHeight=71;FirstPersonArms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None);
        GetMesh()->SetRelativeLocation(FVector(0,0,-56));
        const TCHAR* ClipPath=VehicleSeat==0?TEXT("/Game/Persona/Heists/Animations/A_Driving.A_Driving"):TEXT("/Game/Persona/Heists/Animations/A_SedanPassenger.A_SedanPassenger");
        if(auto Clip=LoadObject<UAnimSequence>(nullptr,ClipPath))
        {
            GetMesh()->PlayAnimation(Clip,true);
            FirstPersonArms->AttachToComponent(GetMesh(),FAttachmentTransformRules::SnapToTargetNotIncludingScale);
            FirstPersonArms->SetVisibility(false);
        }
        for(auto P:Interaction->Slots)if(P){P->bStowed=true;P->OnRep_Holder();}
        if(auto PC=Cast<APlayerController>(Controller);PC && IsLocallyControlled())PC->SetControlRotation(FRotator(0,LastVehicleYaw,0));
    }
    else
    {
        if(bGearMouseMode){bGearMouseMode=false;if(auto PC=Cast<APersonaPlayerController>(Controller);PC && IsLocallyControlled())PC->VehicleCursor(false);}
        bGearMouseHeld=false;DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);GetMesh()->UnHideBoneByName(TEXT("head"));GetMesh()->SetOwnerNoSee(!bNPC);
        BaseEyeHeight=68;FirstPersonArms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
        SetActorRotation(FRotator(0,GetActorRotation().Yaw,0));
        if(IsAlive()){GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);GetCharacterMovement()->SetMovementMode(MOVE_Walking);}
        GetMesh()->SetRelativeLocation(FVector(0,0,-90));GetMesh()->SetAnimationMode(EAnimationMode::AnimationBlueprint);
        FirstPersonArms->AttachToComponent(Camera,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        FirstPersonArms->SetRelativeLocationAndRotation(FVector(0,0,-158),FRotator(0,-90,0));FirstPersonArms->SetAnimationMode(EAnimationMode::AnimationBlueprint);
        if(HasAuthority())Interaction->RefreshEquipped();
        VehicleInputSequence=0;VehicleInputElapsed=0;
    }
}
void APersonaCharacter::TickVehicle(float Delta)
{
    if(!Vehicle || VehicleSeat<0 || !IsAlive())return;
    const FVector Seat=Vehicle->Marker(FName(*FString::Printf(TEXT("Seat%d"),VehicleSeat)));
    GetCharacterMovement()->DisableMovement();GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    // The seat inherits the chassis exactly once; no competing world-space teleport.
    if(GetRootComponent()->GetAttachParent()!=Vehicle->GetMesh())OnRep_Vehicle();
    if(!IsLocallyControlled())return;
    auto PC=Cast<APlayerController>(Controller);if(!PC)return;
    FRotator View=PC->GetControlRotation();View.Yaw+=FMath::FindDeltaAngleDegrees(LastVehicleYaw,Vehicle->GetActorRotation().Yaw);PC->SetControlRotation(View);LastVehicleYaw=Vehicle->GetActorRotation().Yaw;
    if(VehicleSeat!=0 || bTransit)return;
    // The opt-in diagnostic driver supplies the same validated analogue input
    // through ServerDrive, without competing with keyboard polling.
    if(Vehicle->ActorHasTag(TEXT("PersonaDiagnosticDrive")))return;
    FPersonaVehicleInput Input;Input.Throttle=PC->IsInputKeyDown(EKeys::W)?1:0;Input.Brake=PC->IsInputKeyDown(EKeys::S)?1:0;ClutchPedal=bGearMouseHeld || PC->IsInputKeyDown(EKeys::LeftShift)?1:FMath::FInterpConstantTo(ClutchPedal,0,Delta,3.8f);Input.Clutch=ClutchPedal;
    Input.Steering=(PC->IsInputKeyDown(EKeys::D)?1:0)-(PC->IsInputKeyDown(EKeys::A)?1:0);Input.Handbrake=Vehicle->Handbrake;Input.CabinControls=Interaction->CasinoPanel && Interaction->CasinoPanel->IsInViewport();
    const auto PersonaPC=Cast<APersonaPlayerController>(PC);const bool OtherUI=PersonaPC && (PersonaPC->IsPanelOpen() || PersonaPC->bTerminalOpen);
    if(OtherUI){Input=FPersonaVehicleInput();Input.Brake=1;}
    const bool Cursor=bGearMouseHeld && !OtherUI;
    if(Cursor!=bGearMouseMode){bGearMouseMode=Cursor;if(auto ControllerPC=Cast<APersonaPlayerController>(PC);ControllerPC && !OtherUI)ControllerPC->VehicleCursor(Cursor);}

    VehicleInputElapsed+=Delta;if(VehicleInputElapsed>=.05f){VehicleInputElapsed=0;if(VehicleInputSequence==0)ServerVehicleAction(TEXT("assist"),Cast<APersonaPlayerController>(PC) && Cast<APersonaPlayerController>(PC)->bClutchAssist?1:0);ServerDrive(Vehicle,Input,++VehicleInputSequence);}
    if(Input.CabinControls || OtherUI)return;
    const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five};
    for(int32 I=0;I<5;++I)if(PC->WasInputKeyJustPressed(Keys[I]))ServerVehicleAction(TEXT("gear"),I+1);
    if(PC->WasInputKeyJustPressed(EKeys::R))ServerVehicleAction(TEXT("gear"),-1);
    if(PC->WasInputKeyJustPressed(EKeys::N))ServerVehicleAction(TEXT("gear"),0);
    if(PC->WasInputKeyJustPressed(EKeys::F))ServerVehicleAction(TEXT("starter"));
}
void APersonaCharacter::ServerDrive_Implementation(APersonaHeistVehicle* Car,const FPersonaVehicleInput& Input,int32 Sequence)
{if(Car && Vehicle==Car)Car->ReceiveInput(this,Input,Sequence);}
void APersonaCharacter::ServerVehicleAction_Implementation(const FString& Action,int32 Value)
{if(Vehicle)Vehicle->Action(this,Action,Value);}

void APersonaCharacter::GearMouseStart(){if(Vehicle && VehicleSeat==0 && !bTransit)bGearMouseHeld=true;}
void APersonaCharacter::GearMouseEnd(){bGearMouseHeld=false;}
