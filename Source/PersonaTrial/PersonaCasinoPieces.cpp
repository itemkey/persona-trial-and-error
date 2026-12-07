#include "PersonaCasinoTables.h"
#include "Components/BoxComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "PersonaCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "GameFramework/GameStateBase.h"
#include "EngineUtils.h"

void APersonaCasinoPiece::Tick(float Delta)
{
    Super::Tick(Delta);if(!Table && !Cashier)return;auto A=APersonaCasinoTable::Assets();if(!A)return;
    Label->SetVisibility(false);const float Time=GetWorld()->GetGameState()?GetWorld()->GetGameState()->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();
    const auto PC=GetWorld()->GetFirstPlayerController();const auto C=PC?Cast<APersonaCharacter>(PC->GetPawn()):nullptr;const bool Own=C && (Cashier?C->PersistentId==OwnerId:C->CasinoTable==Table && C->CasinoSeat==Seat);
    const bool Money=PieceRole==TEXT("Pocket") || PieceRole==TEXT("Bankroll") || PieceRole==TEXT("Wager") || PieceRole==TEXT("Pot") || PieceRole==TEXT("Payout") || PieceRole==TEXT("CashBills") || PieceRole==TEXT("CashChips");
    APersonaCharacter* Holder=nullptr;for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(I->CasinoGripPiece==this){Holder=*I;break;}
    Mesh->SetRelativeLocation(FVector::ZeroVector);Mesh->SetRelativeRotation(Cashier?FRotator(0,90,0):APersonaCasinoTable::Facing(Seat));Mesh->SetRelativeScale3D(FVector::OneVector);Mesh->SetVisibility(true);Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    if(auto Hitbox=FindComponentByClass<UBoxComponent>())Hitbox->SetCollisionEnabled(PieceRole==TEXT("Card") || (Money && Amount>0)?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    if(PieceRole==TEXT("Card"))
    {
        // The printed mesh is a nearly coplanar surface, not a reliable target.
        // The attached query box follows the actual dealt/lifted card pose.
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(HeardCardAt!=Started){HeardCardAt=Started;if(Time-Started>=0 && Time-Started<.9f)if(auto Sound=A->Sounds.FindRef(TEXT("Card")))UGameplayStatics::PlaySoundAtLocation(this,Sound,GetActorLocation(),.2f);}
        const int32 Face=PublicFace>=0?PublicFace:Own && (C->CasinoPeeking || Table->Game==TEXT("blackjack"))?PrivateFace:-1;Mesh->SetStaticMesh(A->Cards.IsValidIndex(Face)?A->Cards[Face]:A->Back);
        const float Alpha=FMath::Clamp((Time-Started)/.7f,0.f,1.f);const FVector Destination=GetRootComponent()->GetRelativeLocation();
        Mesh->SetRelativeLocation((Start-Destination)*(1-FMath::SmoothStep(0.f,1.f,Alpha))+FVector(0,0,FMath::Sin(Alpha*PI)*3));
    }
    else if(Money)
    {
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Mesh->SetVisibility(false);Mesh->SetRelativeScale3D(FVector::OneVector);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(HeardAmount!=Amount){if(HeardAmount>=0 && PieceRole==TEXT("Wager"))if(auto Sound=A->Sounds.FindRef(TEXT("Chips")))UGameplayStatics::PlaySoundAtLocation(this,Sound,GetActorLocation(),.25f);HeardAmount=Amount;}
        const int32 HeldAmount=Holder?FMath::Clamp(Holder->CasinoGripAmount,0,Amount):0;const int32 Display=Amount-HeldAmount;
        if(CachedAmount!=Display || CachedPreview!=HeldAmount)
        {
            CachedAmount=Display;CachedPreview=HeldAmount;const bool Bills=PieceRole==TEXT("CashBills");const int32 Values[]={100,Bills?1:25,5,1};
            FBox Bounds(ForceInit);
            for(int32 Group=0;Group<2;++Group){int32 Left=Group?HeldAmount:Display;for(int32 I=0;I<4;++I){auto Stack=Stacks[Group*4+I];Stack->ClearInstances();auto Asset=A->Props.FindRef(Bills?FName(I==0?TEXT("CashBundle"):TEXT("CashBill")):FName(*FString::Printf(TEXT("Chip_%d"),Values[I])));Stack->SetStaticMesh(Asset);const int32 Count=Bills && I>=2?0:Left/Values[I];Left%=Values[I];if(!Asset)continue;const FBox Box=Asset->GetBoundingBox();const float Pitch=Box.GetSize().Z+(Bills?.005f:.025f);for(int32 N=0;N<Count;++N){const FVector At(Bills?(I==0?-8.f:8.f):(I-1.5f)*5,0,-Box.Min.Z+N*Pitch+.05f);Stack->AddInstance(FTransform(FRotator::ZeroRotator,At,FVector::OneVector));if(!Group)Bounds+=Box.ShiftBy(At);}}}
            if(auto Hitbox=FindComponentByClass<UBoxComponent>();Hitbox && Bounds.IsValid){Hitbox->AttachToComponent(GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);const FRotator Rotation=Cashier?FRotator::ZeroRotator:APersonaCasinoTable::Facing(Seat);Bounds=Bounds.TransformBy(FTransform(Rotation));Hitbox->SetRelativeLocation(Bounds.GetCenter());Hitbox->SetBoxExtent(Bounds.GetExtent().ComponentMax(FVector(10,6,2))+FVector(2,2,1.5f));}

        }
        const float Travel=PieceRole==TEXT("Wager") || PieceRole==TEXT("Pot")?1-FMath::SmoothStep(0.f,1.f,FMath::Clamp((Time-Started)/.7f,0.f,1.f)):0;
        for(int32 I=0;I<Stacks.Num();++I){auto Stack=Stacks[I];Stack->SetVisibility(I<4?Display>0:HeldAmount>0);Stack->SetAbsolute(I>=4,I>=4,true);Stack->SetRelativeScale3D(FVector::OneVector);if(I<4){Stack->SetRelativeRotation(Cashier?FRotator::ZeroRotator:APersonaCasinoTable::Facing(Seat));Stack->SetRelativeLocation((Start-GetRootComponent()->GetRelativeLocation())*Travel);}if(I>=4 && Holder){Stack->SetWorldLocation(Holder->CasinoGripTarget);Stack->SetWorldRotation(Holder->GetActorRotation());}}
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);if(auto Hitbox=FindComponentByClass<UBoxComponent>())Hitbox->SetCollisionEnabled(Amount>0?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    }
    else if(PieceRole==TEXT("Deck")){Mesh->SetStaticMesh(A->Back);Mesh->SetRelativeScale3D(FVector(1,1,20));}
    else if(PieceRole==TEXT("Wheel"))
    {
        Mesh->SetStaticMesh(A->Wheel);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);const float Left=Table->Phase==3?FMath::Clamp(Table->Deadline-Time,0.f,6.f):0;
        const int32 Sequence[]={0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26};int32 Index=0;for(int32 I=0;I<37;++I)if(Sequence[I]==Table->WheelResult)Index=I;
        Mesh->SetRelativeRotation(FRotator(0,Left*Left*60,0));
        auto Ball=Stacks[0];Ball->SetStaticMesh(A->Props.FindRef(TEXT("RouletteBall")));Ball->SetVisibility(Table->Phase>=3 && Table->WheelResult>=0);const float Angle=FMath::DegreesToRadians(-Index*360.f/37+Left*Left*240);const FTransform At(FVector(FMath::Cos(Angle)*37,FMath::Sin(Angle)*37,4.8f));if(Ball->GetInstanceCount())Ball->UpdateInstanceTransform(0,At,false,true);else Ball->AddInstance(At);
    }
    else if(PieceRole==TEXT("Seat") || PieceRole==TEXT("Hand"))
    {
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Mesh->SetVisibility(false);Mesh->SetRelativeScale3D(PieceRole==TEXT("Seat")?FVector(.7,.7,.9):FVector(.18,.18,.12));
        if(PieceRole==TEXT("Seat")){const bool Occupied=Table->VisiblePlayers.ContainsByPredicate([&](const auto& P){return P.Seat==Seat && P.Seated;});Mesh->SetCollisionEnabled(Occupied?ECollisionEnabled::NoCollision:ECollisionEnabled::QueryOnly);}
    }
    else if(PieceRole==TEXT("Die") || PieceRole==TEXT("DiceCup"))
    {
        Mesh->SetStaticMesh(A->Die);const float End=Seat<0 && Table->Phase==3?Table->Deadline:Started+A->DiceRollSeconds;const float Left=FMath::Max(0.f,End-Time);const bool Rolling=Left>0 && (Seat<0?Table->Phase==3:Table->Phase>=2);const FVector Normals[]={FVector(0,0,1),FVector(0,-1,0),FVector(-1,0,0),FVector(1,0,0),FVector(0,1,0),FVector(0,0,-1)};Mesh->SetRelativeRotation(Rolling?FRotator(Left*650,Left*370,Left*470):FQuat::FindBetweenNormals(Normals[FMath::Clamp(Value-1,0,5)],FVector::UpVector).Rotator());const FQuat Q=Mesh->GetRelativeRotation().Quaternion();const FBox B=A->Die->GetBoundingBox();float Bottom=FLT_MAX;for(int32 I=0;I<8;++I)Bottom=FMath::Min(Bottom,Q.RotateVector(FVector((I&1)?B.Max.X:B.Min.X,(I&2)?B.Max.Y:B.Min.Y,(I&4)?B.Max.Z:B.Min.Z)).Z);Mesh->SetRelativeLocation(FVector(0,0,-Bottom+.1f+(Rolling?FMath::Abs(FMath::Sin(Left*10))*2:0)));
    }
    else if(PieceRole==TEXT("DuelGun")){Mesh->SetStaticMesh(A->Props.FindRef(TEXT("DuelGun")));Mesh->SetWorldTransform(Table->DuelWeaponPose());}
    else if(PieceRole==TEXT("TurnMarker")){Mesh->SetStaticMesh(A->Props.FindRef(TEXT("BetSpot")));Mesh->SetRelativeScale3D(FVector(1.4f,1.4f,1));Mesh->SetRelativeLocation(FVector(0,0,.2f));Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);}
    else if(auto Prop=A->Props.FindRef(PieceRole))Mesh->SetStaticMesh(Prop);
    else {Mesh->SetVisibility(false);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);}
    if(Holder && !Money)
    {
        Mesh->SetWorldLocation(Holder->CasinoGripTarget);
        if(PieceRole==TEXT("Card")){Mesh->SetWorldRotation(FRotationMatrix::MakeFromXZ(Holder->Camera->GetRightVector(),(Holder->GetPawnViewLocation()-Mesh->GetComponentLocation()).GetSafeNormal()).Rotator());}
    }

    if(PieceRole==TEXT("Card"))
    {
        // The printed mesh is a nearly coplanar surface, not a reliable target.
        // The attached query box follows the actual dealt/lifted card pose.
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        APersonaCharacter* Viewer=nullptr;for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(I->CasinoTable==Table && I->PersistentId==OwnerId){Viewer=*I;break;}
        PeekAlpha=FMath::FInterpTo(PeekAlpha,Viewer && Viewer->CasinoPeeking?1.f:0.f,Delta,14);if(Viewer && PeekAlpha>.001f){int32 Count=2;for(const auto& P:Table->VisiblePlayers)if(P.Id==OwnerId)Count=P.Cards;
            const FVector Right=Viewer->Camera->GetRightVector(),Up=Viewer->Camera->GetUpVector();const FVector At=Viewer->Camera->GetComponentLocation()+Viewer->Camera->GetForwardVector()*49+Up*(-1.5f)+Right*((Value-(Count-1)*.5f)*8.5f);
            Mesh->SetWorldLocation(FMath::Lerp(Mesh->GetComponentLocation(),At,PeekAlpha));Mesh->SetWorldRotation(FQuat::Slerp(Mesh->GetComponentQuat(),FRotationMatrix::MakeFromXZ(Right,-Viewer->Camera->GetForwardVector()).ToQuat(),PeekAlpha));
        }
    }
}
