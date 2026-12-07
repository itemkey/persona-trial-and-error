#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaDisplay.h"
#include "GameFramework/GameStateBase.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "Dom/JsonObject.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Fonts/FontMeasure.h"
#include "Rendering/SlateRenderer.h"

namespace {
FString DefaultGroup(const FString& Game){return Game==TEXT("holdem")?TEXT("BOARD"):Game==TEXT("blackjack")?TEXT("HOUSE"):FString();}
bool VisibleCard(const APersonaCasinoPiece* P,const FString& Group,const APersonaCharacter* C)
{
    if(P->PieceRole!=TEXT("Card") || P->OwnerId==C->PersistentId)return false;
    if(!Group.IsEmpty())return P->OwnerId==Group && (P->PublicFace>=0 || Group==TEXT("HOUSE"));
    return P->PublicFace>=0;
}
}
void UPersonaCasinoPanel::SetTableLook(bool Show)
{
    if(!TableMode || (Show && !DialogKind.IsEmpty()) || Show==TableLook)return;
    auto PC=GetOwningPlayer();if(!PC)return;TableLook=Show;PC->ResetIgnoreLookInput();PC->SetIgnoreLookInput(true);
    if(auto Controller=Cast<APersonaPlayerController>(PC);Controller && (Controller->IsPauseOpen() || Controller->IsPanelOpen())){RefreshTableControls();return;}
    PC->bShowMouseCursor=!Show;
    if(Show){SeenHints|=2;PC->SetInputMode(FInputModeGameOnly());}
    else {
        FInputModeGameAndUI Mode;Mode.SetWidgetToFocus(TakeWidget());Mode.SetHideCursorDuringCapture(false);PC->SetInputMode(Mode);
        int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=GetCachedGeometry().GetLocalSize();if(Size.X>0 && Size.Y>0)PC->SetMouseLocation(FMath::RoundToInt(TablePointer.X*X/Size.X),FMath::RoundToInt(TablePointer.Y*Y/Size.Y));
    }
    RefreshTableControls();
}
void UPersonaCasinoPanel::ClearInspection()
{
    for(auto M:InspectionMeshes)if(IsValid(M))M->DestroyComponent();InspectionMeshes.Reset();InspectionKey.Reset();InspectionOwner.Reset();InspectPublic=false;InspectionMin=InspectionMax=FVector2D::ZeroVector;
}
void UPersonaCasinoPanel::NativeDestruct(){ClearInspection();SetTableLook(false);Super::NativeDestruct();}
bool UPersonaCasinoPanel::CanInspect() const
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C || !C->CasinoTable || !TableData)return false;
    const FString Game=TableData->GetStringField(TEXT("game"));if(Game==TEXT("roulette"))return true;if(Game==TEXT("dice") && TableData->GetIntegerField(TEXT("phase"))<2)return false;
    for(TActorIterator<APersonaCasinoPiece>P(GetWorld());P;++P)if(P->Table==C->CasinoTable){if(Game==TEXT("dice")){if(P->PieceRole==TEXT("Die") && (P->Seat<0 || P->Seat==C->CasinoSeat))return true;}else if(VisibleCard(*P,DefaultGroup(Game),C))return true;}
    return false;
}
void UPersonaCasinoPanel::ToggleInspection(const FString& Owner)
{
    if(TableData && TableData->GetStringField(TEXT("game"))==TEXT("dice")){InspectPublic=true;return;}
    if(Owner.IsEmpty() && InspectPublic){ClearInspection();return;}
    FString Group=Owner.IsEmpty() && TableData?DefaultGroup(TableData->GetStringField(TEXT("game"))):Owner;
    if(Group.IsEmpty() && TableData && TableData->GetStringField(TEXT("game"))==TEXT("draw"))if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))for(TActorIterator<APersonaCasinoPiece>P(GetWorld());P;++P)if(P->Table==C->CasinoTable && VisibleCard(*P,FString(),C)){Group=P->OwnerId;break;}
    if(InspectPublic && InspectionOwner==Group){ClearInspection();return;}
    InspectionOwner=Group;InspectionKey.Reset();InspectPublic=true;
}
void UPersonaCasinoPanel::TickInspection(float Delta)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!InspectPublic || !C || !C->CasinoTable || !TableData || !PC)return;
    auto A=C->CasinoTable->Assets();if(!A)return;const FString Game=TableData->GetStringField(TEXT("game"));const bool Dice=Game==TEXT("dice"),Roulette=Game==TEXT("roulette");
    TArray<APersonaCasinoPiece*> Items;
    if(!Roulette)for(TActorIterator<APersonaCasinoPiece>P(GetWorld());P;++P)if(P->Table==C->CasinoTable && (Dice?(P->PieceRole==TEXT("Die") && (P->Seat<0 || P->Seat==C->CasinoSeat)):VisibleCard(*P,InspectionOwner,C)))Items.Add(*P);
    Items.Sort([](const APersonaCasinoPiece& L,const APersonaCasinoPiece& R){return L.Seat==R.Seat?L.Amount<R.Amount:L.Seat<R.Seat;});
    FString Key=C->CasinoTable->GetName()+Game+InspectionOwner;
    for(auto P:Items)Key+=P->GetName()+FString::FromInt(P->PublicFace);
    if(Key!=InspectionKey){for(auto M:InspectionMeshes)if(IsValid(M))M->DestroyComponent();InspectionMeshes.Reset();InspectionKey=Key;
        const int32 Count=Roulette?3:Items.Num();
        for(int32 I=0;I<Count;++I){auto M=NewObject<UStaticMeshComponent>(C);M->SetupAttachment(C->Camera);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(false);M->SetOnlyOwnerSee(true);M->SetCanEverAffectNavigation(false);M->SetStaticMesh(Roulette?(I==0?A->Props.FindRef(TEXT("RouletteLayout")):I==1?A->Wheel:A->Props.FindRef(TEXT("RouletteBall"))):Dice?A->Die:Items[I]->PublicFace>=0 && A->Cards.IsValidIndex(Items[I]->PublicFace)?A->Cards[Items[I]->PublicFace]:A->Back);M->RegisterComponent();InspectionMeshes.Add(M);}
    }
    const FVector Origin=C->Camera->GetComponentLocation(),Forward=C->Camera->GetForwardVector(),Right=C->Camera->GetRightVector(),Up=C->Camera->GetUpVector();const FQuat Front=FRotationMatrix::MakeFromXZ(Right,-Forward).ToQuat();
    InspectionMin=FVector2D(FLT_MAX,FLT_MAX);InspectionMax=FVector2D(-FLT_MAX,-FLT_MAX);int32 VX,VY;PC->GetViewportSize(VX,VY);const FVector2D Scale=GetCachedGeometry().GetLocalSize()/FVector2D(VX,VY);
    auto Project=[&](FVector Point){FVector2D P;PC->ProjectWorldLocationToScreen(Point,P);return P*Scale;};
    const auto CaptionSpec=Dice?A->DiceInspection:A->PublicInspection;
    InspectionTitle=Project(Origin+Forward*(Roulette?90.f:CaptionSpec.X)+Up*(Roulette?38.f:Dice?CaptionSpec.Z+15.f:CaptionSpec.Z+10.f));
    InspectionPlayerTitle=Project(Origin+Forward*CaptionSpec.X+Up*(CaptionSpec.Z));
    int32 DealerDie=0,PlayerDie=0;
    for(int32 I=0;I<InspectionMeshes.Num();++I){auto M=InspectionMeshes[I];if(!M || !M->GetStaticMesh())continue;
        const FVector Spec=Dice?A->DiceInspection:A->PublicInspection;FVector At=Origin+Forward*Spec.X+Up*Spec.Z;FQuat Rotation=Front;float Size=1;
        if(Roulette){Size=I==0?.70f:I==1?.40f:1.4f;At=Origin+Forward*90+Up*16+Right*(I==0?24:-45);if(I>0){const float Time=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();const float Left=C->CasinoTable->Phase==3?FMath::Clamp(C->CasinoTable->Deadline-Time,0.f,6.f):0;Rotation=Front*FQuat(FVector::UpVector,FMath::DegreesToRadians(Left*Left*60));if(I==2){const int32 Sequence[]={0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26};int32 Index=0;for(int32 J=0;J<37;++J)if(Sequence[J]==C->CasinoTable->WheelResult)Index=J;const float Angle=FMath::DegreesToRadians(-Index*360.f/37+Left*Left*240);At+=Front.RotateVector(FVector(FMath::Cos(Angle)*37,FMath::Sin(Angle)*37,4.8f)*.40f);Rotation=Front;}}}
        else if(Dice){const bool Dealer=Items[I]->Seat<0;const int32 Index=Dealer?DealerDie++:PlayerDie++;At+=Right*(Index?7.f:-7.f)+Up*(Dealer?8.f:-7.f);Size=2.8f;const FVector Normals[]={FVector(0,0,1),FVector(0,-1,0),FVector(-1,0,0),FVector(1,0,0),FVector(0,1,0),FVector(0,0,-1)};const float Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();const float End=Dealer && C->CasinoTable->Phase==3?C->CasinoTable->Deadline:Items[I]->Started+A->DiceRollSeconds;const float Left=FMath::Max(0.f,End-Now);Rotation=Front*(Left>0?FRotator(Left*650,Left*370,Left*470).Quaternion():FQuat::FindBetweenNormals(Normals[FMath::Clamp(Items[I]->Value-1,0,5)],FVector::UpVector));At+=Up*(Left>0?FMath::Abs(FMath::Sin(Left*8))*1.6f:0);}
        else {Size=1.3f;At+=Right*((I-(Items.Num()-1)*.5f)*11.5f);}
        const FBox Box=M->GetStaticMesh()->GetBoundingBox();const FVector Pivot=Roulette && I>0?FVector::ZeroVector:Box.GetCenter();M->SetWorldScale3D(FVector(Size));M->SetWorldRotation(Rotation);M->SetWorldLocation(At-Rotation.RotateVector(Pivot*Size));M->SetVisibility(DialogKind.IsEmpty() && (!Roulette || I!=2 || (C->CasinoTable->Phase>=3 && C->CasinoTable->WheelResult>=0)));if(Roulette && I==0)InspectionTransform=M->GetComponentTransform();
        for(int32 V=0;V<8;++V){FVector2D P;if(PC->ProjectWorldLocationToScreen(M->GetComponentTransform().TransformPosition(FVector((V&1)?Box.Max.X:Box.Min.X,(V&2)?Box.Max.Y:Box.Min.Y,(V&4)?Box.Max.Z:Box.Min.Z)),P)){P*=Scale;InspectionMin.X=FMath::Min(InspectionMin.X,P.X);InspectionMin.Y=FMath::Min(InspectionMin.Y,P.Y);InspectionMax.X=FMath::Max(InspectionMax.X,P.X);InspectionMax.Y=FMath::Max(InspectionMax.Y,P.Y);}}
    }
}
bool UPersonaCasinoPanel::InspectionHit() const
{return InspectPublic && !InspectionMeshes.IsEmpty() && TablePointer.X>=InspectionMin.X-8 && TablePointer.X<=InspectionMax.X+8 && TablePointer.Y>=InspectionMin.Y-8 && TablePointer.Y<=InspectionMax.Y+8;}
int32 UPersonaCasinoPanel::RouletteChoiceAtPointer() const
{
    auto PC=GetOwningPlayer();if(!PC || !InspectionHit())return -1;int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=GetCachedGeometry().GetLocalSize();FVector O,D;if(!PC->DeprojectScreenPositionToWorld(TablePointer.X*X/Size.X,TablePointer.Y*Y/Size.Y,O,D))return -1;
    const FVector N=InspectionTransform.GetRotation().GetUpVector();const float Den=FVector::DotProduct(N,D);if(FMath::Abs(Den)<.001f)return -1;const FVector P=InspectionTransform.InverseTransformPosition(O+D*FVector::DotProduct(InspectionTransform.GetLocation()-O,N)/Den);
    if(P.Y>=-15 && P.Y<=15 && P.X>=-50 && P.X<=40){if(P.X<-43.45f)return 0;const int32 Col=FMath::RoundToInt((P.X+40)/6.9f),Row=FMath::RoundToInt((10-P.Y)/10.f);if(Col>=0 && Col<12 && Row>=0 && Row<3)return Col*3+Row+1;}
    if(P.Y>15 && P.Y<25){const int32 Col=FMath::RoundToInt((P.X+30)/19.f);if(Col>=0 && Col<4)return Col+37;}return -1;
}
int32 UPersonaCasinoPanel::PaintInspection(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const
{
    if(!InspectPublic || !DialogKind.IsEmpty() || InspectionMeshes.IsEmpty())return Layer;
    const FString Game=TableData->GetStringField(TEXT("game"));FString Caption=Game==TEXT("roulette")?TEXT("Поле рулетки"):Game==TEXT("dice")?TEXT("Дилер"):InspectionOwner==TEXT("BOARD")?TEXT("Карты стола"):InspectionOwner==TEXT("HOUSE")?TEXT("Карты дилера"):TEXT("Открытые карты");
    if(Game==TEXT("draw"))if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))if(C->CasinoTable)for(const auto& P:C->CasinoTable->VisiblePlayers)if(P.Id==InspectionOwner)Caption=TEXT("Карты: ")+P.Name;
    auto Text=[&](FVector2D At,const FString& S){const auto Font=FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16);const auto Size=FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S,Font);FSlateDrawElement::MakeText(Out,Layer+1,G.ToPaintGeometry(Size,FSlateLayoutTransform(At-FVector2D(Size.X*.5f,Size.Y))),S,Font,ESlateDrawEffect::None,FLinearColor::White);};
    bool DealerDice=Game!=TEXT("dice");if(Game==TEXT("dice"))if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))for(TActorIterator<APersonaCasinoPiece>P(GetWorld());P;++P)DealerDice|=P->Table==C->CasinoTable && P->PieceRole==TEXT("Die") && P->Seat<0;
    if(DealerDice)Text(InspectionTitle,Caption);
    if(Game==TEXT("dice"))Text(InspectionPlayerTitle,TEXT("Вы"));
    if(Game==TEXT("roulette")){
        auto PC=GetOwningPlayer();int32 X,Y;PC->GetViewportSize(X,Y);const auto Scale=G.GetLocalSize()/FVector2D(X,Y);
        auto Frame=[&](int32 Choice,FLinearColor Color){const FVector Centre=Choice==0?FVector(-47,0,.7f):Choice<=36?FVector(-40+(Choice-1)/3*6.9f,10-(Choice-1)%3*10,.7f):FVector(-30+(Choice-37)*19,19,.7f);const FVector Half=Choice==0?FVector(3.2f,15,0):Choice<=36?FVector(3.3f,4.8f,0):FVector(9,4,0);TArray<FVector2D> Points;for(int32 I:{0,1,2,3,0}){FVector2D P;if(PC->ProjectWorldLocationToScreen(InspectionTransform.TransformPosition(Centre+FVector((I==0 || I==3)?-Half.X:Half.X,I<2?-Half.Y:Half.Y,0)),P))Points.Add(P*Scale);}if(Points.Num()==5)FSlateDrawElement::MakeLines(Out,Layer+2,G.ToPaintGeometry(),Points,ESlateDrawEffect::None,Color,true,2.f);};
        Frame(TableData->GetIntegerField(TEXT("betChoice")),FLinearColor::White);const int32 Result=TableData->GetIntegerField(TEXT("wheelResult"));if(TableData->GetIntegerField(TEXT("phase"))==4 && Result>=0)Frame(Result,FLinearColor(.35f,.85f,.55f));
    }
    return Layer+2;
}
