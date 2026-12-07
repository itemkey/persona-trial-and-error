#include "PersonaProgression.h"
#include "PersonaCharacter.h"
#include "Components/VerticalBox.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "GameFramework/GameStateBase.h"

int32 UPersonaCasinoPanel::NativePaint(const FPaintArgs& Args,const FGeometry& G,const FSlateRect& Cull,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool Enabled) const
{
    Layer=Super::NativePaint(Args,G,Cull,Out,Layer,Style,Enabled);if(TableMode)return PaintInspection(G,Out,PaintParticipants(G,Out,Layer));if(!LockMode)return Layer;
    const FVector2D C=G.GetLocalSize()*.5f;const auto Brush=FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
    auto Box=[&](FVector2D P,FVector2D S,FLinearColor Color){FSlateDrawElement::MakeBox(Out,Layer+1,G.ToPaintGeometry(S,FSlateLayoutTransform(P)),Brush,ESlateDrawEffect::None,Color);};
    auto Text=[&](FVector2D P,const FString& V,int32 Size){FSlateDrawElement::MakeText(Out,Layer+2,G.ToPaintGeometry(FVector2D(500,45),FSlateLayoutTransform(P)),V,FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),Size),ESlateDrawEffect::None,FLinearColor(.85f,.89f,.92f));};
    Box(C-FVector2D(270,210),FVector2D(540,420),FLinearColor(.008f,.012f,.018f,.98f));Text(C-FVector2D(230,185),LockPhase==0?TEXT("ДВЕРНОЙ ЗАМОК"):TEXT("КОНТАКТ ЗАЖИГАНИЯ"),22);
    if(LockPhase==0)
    {
        TArray<FVector2D> Ring;for(int32 I=0;I<=64;++I){const float A=I*2*PI/64;Ring.Add(C+FVector2D(FMath::Cos(A),FMath::Sin(A))*92);}
        FSlateDrawElement::MakeLines(Out,Layer+2,G.ToPaintGeometry(),Ring,ESlateDrawEffect::None,FLinearColor(.4f,.46f,.5f),true,4);
        const float A=FMath::DegreesToRadians(PickAngle-90);const FVector2D End=C+FVector2D(FMath::Cos(A),FMath::Sin(A))*135;
        FSlateDrawElement::MakeLines(Out,Layer+3,G.ToPaintGeometry(),{C,End},ESlateDrawEffect::None,FLinearColor(.82f,.85f,.86f),true,4);
        const float T=FMath::DegreesToRadians(-90+PlugTurn*90);FSlateDrawElement::MakeLines(Out,Layer+3,G.ToPaintGeometry(),{C,C+FVector2D(FMath::Cos(T),FMath::Sin(T))*60},ESlateDrawEffect::None,FLinearColor(.55f,.65f,.7f),true,9);
        Box(C+FVector2D(-180,125),FVector2D(360,8),FLinearColor(.12f,.15f,.18f));Box(C+FVector2D(-180,125),FVector2D(360*LockStrain,8),FLinearColor(.7f,.22f,.13f));
        Text(C+FVector2D(-230,150),TEXT("A / D — отмычка    ЛКМ — натяжение"),15);Text(C+FVector2D(-230,176),TEXT("Ослабьте натяжение при сопротивлении · Esc — выйти"),12);
    }
    else
    {
        const float T=GetWorld()->GetGameState()?GetWorld()->GetGameState()->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();const float Needle=(FMath::Sin((T-LockClock)*2.8f)+1)*.5f;
        Box(C+FVector2D(-200,-10),FVector2D(400,28),FLinearColor(.12f,.15f,.18f));Box(C+FVector2D(-200+400*.68f,-10),FVector2D(400*.14f,28),FLinearColor(.25f,.55f,.42f));Box(C+FVector2D(-202+Needle*400,-18),FVector2D(4,44),FLinearColor(.95f,.95f,.9f));
        Text(C+FVector2D(-220,100),TEXT("Space — соединить контакт в выделенной зоне"),15);
    }
    return Layer+4;
}
void UPersonaCasinoPanel::NativeTick(const FGeometry& G,float Delta)
{
    Super::NativeTick(G,Delta);if(CashierMode){TickCashier(Delta);return;}if(TableMode){TickTable(Delta);return;}if(!LockMode)return;auto PC=GetOwningPlayer();auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!PC || !C)return;
    PickAngle=FMath::Clamp(PickAngle+((PC->IsInputKeyDown(EKeys::D)?1:0)-(PC->IsInputKeyDown(EKeys::A)?1:0))*Delta*70,-90.f,90.f);
    LockSend+=Delta;if(LockPhase==0 && LockSend>=.08f){LockSend=0;C->Interaction->ServerCasino(RoundId,Step,PC->IsInputKeyDown(EKeys::LeftMouseButton)?TEXT("tension"):TEXT("relax"),FMath::RoundToInt(PickAngle));}
    if(LockPhase==1 && PC->WasInputKeyJustPressed(EKeys::SpaceBar))C->Interaction->ServerCasino(RoundId,Step,TEXT("contact"),0);
}
