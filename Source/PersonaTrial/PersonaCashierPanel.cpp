#include "PersonaProgression.h"
#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "Blueprint/WidgetTree.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/TextBlock.h"
#include "Components/CanvasPanelSlot.h"
#include "Camera/CameraComponent.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "EngineUtils.h"

void UPersonaCasinoPanel::UpdateCashier(const FString& Text)
{
    TSharedPtr<FJsonObject> Data;if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Data) || !Data)return;
    CashierMode=true;TableMode=LockMode=false;TableData=Data;
    for(TActorIterator<APersonaCasinoCashier>I(GetWorld());I;++I)if(I->GetName()==Data->GetStringField(TEXT("actor"))){PhysicalCashier=*I;break;}
    const int64 Ack=FCString::Atoi64(*Data->GetStringField(TEXT("request")));TableSequence=FMath::Max(TableSequence,Ack);if(Ack>=InFlightRequest)WaitingTable=false;
    if(!TableResponse)BuildTable();if(!CashierGreetingShown){CashierGreetingShown=true;if(Data->GetBoolField(TEXT("empty")))OpenSessionDialog(TEXT("talk"),TEXT("Для обмена нужны купюры или фишки."));}const FString Feedback=Data->GetStringField(TEXT("feedback"));if(!Feedback.IsEmpty()){OpenSessionDialog(TEXT("talk"),Feedback.Left(100));}
}
void UPersonaCasinoPanel::TickCashier(float Delta)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!C || !PC || !PhysicalCashier)return;
    if(!TableCameraPlaced){const FVector At=PhysicalCashier->GetActorTransform().TransformPosition(PhysicalCashier->CounterOffset)+FVector(0,0,24);PC->SetControlRotation((At-C->Camera->GetComponentLocation()).Rotation());TablePointer=GetCachedGeometry().GetLocalSize()*.5f;TableCameraPlaced=true;}
    APersonaCasinoPiece* Hit=nullptr;const bool OnCounter=PointerWorld(TablePoint,Hit);if(HoverPiece)HoverPiece->LocalHover=false;HoverPiece=OnCounter?Hit:nullptr;if(HoverPiece)HoverPiece->LocalHover=true;FString Hint;if(!DragPiece && DialogKind.IsEmpty() && PointerClerk())Hint=TEXT("[Поговорить]");
    if(DragPiece)
    {
        C->bShowActionHands=true;DragPiece->LocalAmount=SelectedAmount;
        const FVector Shoulder=C->GetMesh()->GetSocketLocation(TEXT("upperarm_r")),Goal=PhysicalCashier->GetActorTransform().TransformPosition(TablePoint)+FVector(0,0,8);
        C->CasinoGripPiece=DragPiece;C->CasinoGripTarget=Shoulder+(Goal-Shoulder).GetClampedToMaxSize(78);C->CasinoGripTarget.Z=FMath::Max(C->CasinoGripTarget.Z,PhysicalCashier->GetActorLocation().Z+PhysicalCashier->CounterOffset.Z+2);C->CasinoGripAmount=SelectedAmount;TableGripSend-=Delta;
        if(TableGripSend<=0){TableGripSend=.1f;C->Interaction->ServerCashierGrip(PhysicalCashier,DragPiece,C->CasinoGripTarget,SelectedAmount,DragEpoch);}
        Hint=FString::Printf(TEXT("%d · колёсико"),SelectedAmount);
    }
    else if(HoverPiece && HoverPiece->Cashier==PhysicalCashier && HoverPiece->OwnerId==C->PersistentId)
    {
        if(HoverPiece->PieceRole==TEXT("CashBills") && HoverPiece->Amount>0)Hint=TEXT("Взять купюры · ЛКМ");
        else if(HoverPiece->PieceRole==TEXT("CashChips") && HoverPiece->Amount>0)Hint=TEXT("Взять фишки · ЛКМ");
        else if(HoverPiece->PieceRole==TEXT("CashTray"))Hint=TEXT("Передать кассиру");
    }
    if(TableResponse)
    {
        if(GetWorld()->GetTimeSeconds()>=TableFeedbackUntil)TableResponse->SetText(FText::FromString(Hint));const auto Size=GetCachedGeometry().GetLocalSize();
        if(auto HintSlot=Cast<UCanvasPanelSlot>(TableResponse->Slot))HintSlot->SetPosition(FVector2D(FMath::Clamp(TablePointer.X+18,5.f,FMath::Max(5.f,Size.X-420)),FMath::Clamp(TablePointer.Y+24,5.f,FMath::Max(5.f,Size.Y-45))));
    }
}
