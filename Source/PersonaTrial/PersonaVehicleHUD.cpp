#include "PersonaPanel.h"
#include "PersonaCharacter.h"
#include "PersonaFramework.h"
#include "PersonaHeistVehicle.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

namespace
{
FVector2D Centre(const FGeometry& G){return G.GetLocalSize()-FVector2D(175,235);}
FVector2D Notch(int32 Gear)
{
    if(Gear==0)return FVector2D::ZeroVector;
    if(Gear<0)return FVector2D(65,48);
    return FVector2D(((Gear-1)/2-1)*65,(Gear%2)?-48:48);
}
}
int32 UPersonaPanel::PaintVehicle(const FGeometry& G,FSlateWindowElementList& E,int32 Layer) const
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C || !C->Vehicle || !C->IsAlive())return Layer;
    auto PC=Cast<APersonaPlayerController>(GetOwningPlayer());if(PC && (PC->IsPanelOpen() || PC->IsPauseOpen()))return Layer;
    const auto V=C->Vehicle;const auto At=Centre(G);const auto Brush=FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
    auto Box=[&](FVector2D P,FVector2D Size,FLinearColor Color){FSlateDrawElement::MakeBox(E,Layer,G.ToPaintGeometry(Size,FSlateLayoutTransform(P)),Brush,ESlateDrawEffect::None,Color);};
    auto Text=[&](FVector2D P,const FString& Value,int32 Size,FLinearColor Color=FLinearColor(.85f,.88f,.9f))
    {FSlateDrawElement::MakeText(E,Layer+1,G.ToPaintGeometry(FVector2D(300,40),FSlateLayoutTransform(P)),Value,FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),Size),ESlateDrawEffect::None,Color);};
    Box(At-FVector2D(145,150),FVector2D(290,340),FLinearColor(.012f,.018f,.024f,.94f));
    Text(At+FVector2D(-125,-140),FString::Printf(TEXT("%03.0f"),(V->HasAuthority()?V->GetVelocity():V->GetReplicatedMovement().LinearVelocity).Size()*.036f),38);Text(At+FVector2D(-26,-116),TEXT("км/ч"),13);
    Text(At+FVector2D(75,-132),V->Gear==0?TEXT("N"):V->Gear<0?TEXT("R"):FString::FromInt(V->Gear),30);
    const float RPM=FMath::Clamp(V->RPM/6500.f,0.f,1.f);
    for(int32 I=0;I<16;++I)Box(At+FVector2D(-125+I*16,-79),FVector2D(12,9),I<RPM*16?FLinearColor(.75f,.8f,.83f):FLinearColor(.1f,.12f,.14f));
    Text(At+FVector2D(25,97),FString::Printf(TEXT("%.0f об/мин"),V->RPM),12);
    const FVector2D GearAt=At+FVector2D(0,15);
    for(int32 X:{-65,0,65})Box(GearAt+FVector2D(X-2,-48),FVector2D(4,96),FLinearColor(.35f,.4f,.43f));
    Box(GearAt+FVector2D(-65,-2),FVector2D(130,4),FLinearColor(.35f,.4f,.43f));
    for(int32 Gear:{1,2,3,4,5,-1})Text(GearAt+Notch(Gear)+FVector2D(-6,Gear%2 && Gear>0?-28:8),Gear<0?TEXT("R"):FString::FromInt(Gear),15);
    const FVector2D Knob=GearAt+(bGearDragging?GearKnob:Notch(V->Gear));Box(Knob-FVector2D(9,9),FVector2D(18,18),FLinearColor(.86f,.91f,.93f));
    Text(At+FVector2D(100,-12),TEXT("Q"),15);Text(At+FVector2D(-125,97),TEXT("СЦЕПЛЕНИЕ"),11);
    Box(At+FVector2D(-125,115),FVector2D(250,5),FLinearColor(.1f,.13f,.15f));Box(At+FVector2D(-125,115),FVector2D(250*V->Input.Clutch,5),FLinearColor(.65f,.73f,.78f));
    Text(At+FVector2D(-125,132),V->Handbrake?TEXT("(P) РУЧНИК"):TEXT("(P)"),13,V->Handbrake?FLinearColor(.95f,.48f,.35f):FLinearColor(.3f,.35f,.38f));
    Text(At+FVector2D(12,132),V->Engine?TEXT("● МОТОР"):TEXT("○ МОТОР"),13,V->Engine?FLinearColor(.8f,.86f,.9f):FLinearColor(.5f,.5f,.5f));
    Text(At+FVector2D(-125,162),TEXT("↗  E  ВЫЙТИ"),14);
    return Layer+2;
}
FReply UPersonaPanel::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& Event)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());
    if(C && C->Vehicle && C->bGearMouseMode && Event.GetEffectingButton()==EKeys::LeftMouseButton)
    {
        const auto P=G.AbsoluteToLocal(Event.GetScreenSpacePosition())-Centre(G)-FVector2D(0,15);
        if(P.Y>140 && P.Y<175 && FMath::Abs(P.X)<130){C->ServerVehicleAction(TEXT("exit"));return FReply::Handled();}
        if(FMath::Abs(P.X)<110 && FMath::Abs(P.Y)<80)
        {bGearDragging=true;GearKnob=Notch(C->Vehicle->Gear);return FReply::Handled().CaptureMouse(TakeWidget());}
    }
    return Super::NativeOnMouseButtonDown(G,Event);
}
FReply UPersonaPanel::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& Event)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());
    if(bGearDragging && C && C->Vehicle && C->bGearMouseMode)
    {
        auto P=G.AbsoluteToLocal(Event.GetScreenSpacePosition())-Centre(G)-FVector2D(0,15);
        if(FMath::Abs(GearKnob.Y)<14)GearKnob.X=FMath::Clamp(float(P.X),-65.f,65.f);
        const float Column=FMath::RoundToFloat(GearKnob.X/65.f)*65;
        if(FMath::Abs(GearKnob.X-Column)<14){GearKnob.X=Column;GearKnob.Y=FMath::Clamp(float(P.Y),-48.f,48.f);}
        else GearKnob.Y=0;
        int32 Selected=0;
        if(FMath::Abs(GearKnob.Y)>35){const int32 X=FMath::RoundToInt(GearKnob.X/65.f)+1;Selected=X*2+(GearKnob.Y<0?1:2);if(Selected==6)Selected=-1;}
        if(C->Vehicle->Gear!=Selected)C->ServerVehicleAction(TEXT("gear"),Selected);
        return FReply::Handled();
    }
    return Super::NativeOnMouseMove(G,Event);
}
FReply UPersonaPanel::NativeOnMouseButtonUp(const FGeometry& G,const FPointerEvent& Event)
{
    if(bGearDragging && Event.GetEffectingButton()==EKeys::LeftMouseButton){bGearDragging=false;return FReply::Handled().ReleaseMouseCapture();}
    return Super::NativeOnMouseButtonUp(G,Event);
}
