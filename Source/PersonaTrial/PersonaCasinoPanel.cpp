#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "PersonaProgression.h"
#include "GameFramework/GameStateBase.h"
#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaFramework.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/TextBlock.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/VerticalBox.h"
#include "Components/HorizontalBox.h"
#include "Components/SizeBox.h"
#include "Components/EditableTextBox.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Styling/CoreStyle.h"
#include "Camera/CameraComponent.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/ConfigCacheIni.h"

void UPersonaCasinoPanel::UpdateTable(const FString& Text,const TArray<FString>& Actions)
{
    TSharedPtr<FJsonObject> Data;if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Data) || !Data)return;
    TableMode=true;LockMode=CashierMode=false;TableData=Data;TableActions=Actions;
    const int64 Ack=FCString::Atoi64(*Data->GetStringField(TEXT("request")));TableSequence=FMath::Max(TableSequence,Ack);if(Ack>=InFlightRequest)WaitingTable=false;
    if(!TableResponse)BuildTable();RefreshTableControls();
    const FString Feedback=Data->GetStringField(TEXT("feedback"));if(!Feedback.IsEmpty()){TableResponse->SetText(FText::FromString(Feedback.Left(80)));TableFeedbackUntil=GetWorld()->GetTimeSeconds()+3;}
    if(!Data->GetBoolField(TEXT("canPeek")))SetPeek(false);
    if(Data->GetIntegerField(TEXT("phase"))==0 && Data->GetStringField(TEXT("game"))!=TEXT("roulette"))ClearInspection();
}
void UPersonaCasinoPanel::BuildTable()
{
    SetIsFocusable(true);TableButtons.Reset();SessionControls.Reset();
    GConfig->GetBool(TEXT("PersonaTables"),TEXT("Hints"),HintsEnabled,GGameUserSettingsIni);GConfig->GetInt(TEXT("PersonaTables"),TEXT("SeenHints"),SeenHints,GGameUserSettingsIni);
    SessionCanvas=WidgetTree->ConstructWidget<UCanvasPanel>();WidgetTree->RootWidget=SessionCanvas;
    auto Surface=WidgetTree->ConstructWidget<UBorder>();Surface->SetBrushColor(FLinearColor::Transparent);auto Fill=SessionCanvas->AddChildToCanvas(Surface);Fill->SetAnchors(FAnchors(0,0,1,1));Fill->SetOffsets(FMargin(0));
    TableResponse=WidgetTree->ConstructWidget<UTextBlock>();TableResponse->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));TableResponse->SetColorAndOpacity(FLinearColor(.94f,.95f,.93f));TableResponse->SetShadowColorAndOpacity(FLinearColor::Black);TableResponse->SetShadowOffset(FVector2D(1,1));TableResponse->SetVisibility(ESlateVisibility::HitTestInvisible);SessionCanvas->AddChildToCanvas(TableResponse)->SetAutoSize(true);
    SessionWidth=WidgetTree->ConstructWidget<USizeBox>();SessionWidth->SetWidthOverride(500);
    SessionBar=WidgetTree->ConstructWidget<UBorder>();SessionBar->SetBrushColor(FLinearColor(.045f,.05f,.055f,.96f));SessionBar->SetPadding(FMargin(12,9));SessionWidth->SetContent(SessionBar);
    auto At=SessionCanvas->AddChildToCanvas(SessionWidth);At->SetAnchors(FAnchors(.5,1));At->SetAlignment(FVector2D(.5,1));At->SetPosition(FVector2D(0,-16));At->SetAutoSize(true);
    auto Rows=WidgetTree->ConstructWidget<UVerticalBox>();SessionBar->SetContent(Rows);
    SessionStatus=WidgetTree->ConstructWidget<UTextBlock>();SessionStatus->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),17));SessionStatus->SetJustification(ETextJustify::Center);Rows->AddChildToVerticalBox(SessionStatus);
    SessionMode=WidgetTree->ConstructWidget<UTextBlock>();SessionMode->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),15));SessionMode->SetColorAndOpacity(FLinearColor(.72f,.74f,.76f));SessionMode->SetJustification(ETextJustify::Center);Rows->AddChildToVerticalBox(SessionMode);
    SessionHint=WidgetTree->ConstructWidget<UTextBlock>();SessionHint->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),14));SessionHint->SetJustification(ETextJustify::Center);SessionHint->SetColorAndOpacity(FLinearColor(.72f,.74f,.76f));SessionHint->SetText(FText::FromString(TEXT("Shift — осмотр")));Rows->AddChildToVerticalBox(SessionHint);
    SessionDialog=WidgetTree->ConstructWidget<UBorder>();SessionDialog->SetBrushColor(FLinearColor(.045f,.05f,.055f,.98f));SessionDialog->SetPadding(FMargin(18));SessionDialog->SetVisibility(ESlateVisibility::Collapsed);
    auto DialogSize=WidgetTree->ConstructWidget<USizeBox>();DialogSize->SetWidthOverride(570);DialogSize->SetContent(SessionDialog);auto DialogAt=SessionCanvas->AddChildToCanvas(DialogSize);DialogAt->SetAnchors(FAnchors(.5,1));DialogAt->SetAlignment(FVector2D(.5,1));DialogAt->SetPosition(FVector2D(0,TableMode?-165:-84));DialogAt->SetAutoSize(true);
    DialogBody=WidgetTree->ConstructWidget<UVerticalBox>();SessionDialog->SetContent(DialogBody);
    SessionWidth->SetVisibility(TableMode?ESlateVisibility::Visible:ESlateVisibility::Collapsed);
    if(CashierMode){auto Leave=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());Leave->Setup(this,TEXT("Закончить обмен"),TEXT("leave"));TableButtons.Add(Leave);auto ExitAt=SessionCanvas->AddChildToCanvas(Leave);ExitAt->SetAnchors(FAnchors(.5,1));ExitAt->SetAlignment(FVector2D(.5,1));ExitAt->SetPosition(FVector2D(0,-20));ExitAt->SetAutoSize(true);}
}
void UPersonaCasinoPanel::TableAmountChanged(const FText& Text){}
void UPersonaCasinoPanel::CancelTableDrag()
{
    if(IsValid(DragPiece)){
        DragPiece->LocalDragging=false;DragPiece->CachedAmount=-1;
        if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn())){C->CasinoGripPiece=nullptr;if(InFlightRequest!=DragEpoch && PhysicalCashier)C->Interaction->ServerCashierDrop(PhysicalCashier,DragRevision,DragEpoch,TEXT("cancel"),0,TablePoint);C->bShowActionHands=false;}
    }DragPiece=nullptr;
}
void UPersonaCasinoPanel::SetPeek(bool Show)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C)return;
    if(InspectCards==Show && C->CasinoPeeking==Show)return;InspectCards=Show;C->CasinoPeeking=Show;
    if(C->CasinoTable)C->Interaction->ServerTablePeek(C->CasinoTable,Show);
    if(Show){if(C->CasinoTable)if(auto A=C->CasinoTable->Assets())if(auto Sound=A->Sounds.FindRef(TEXT("Cloth")))UGameplayStatics::PlaySoundAtLocation(this,Sound,C->GetActorLocation(),.15f);SeenHints|=1;GConfig->SetInt(TEXT("PersonaTables"),TEXT("SeenHints"),SeenHints,GGameUserSettingsIni);GConfig->Flush(false,GGameUserSettingsIni);}
}
void UPersonaCasinoPanel::TableAction(const FString& Op,int32 Amount)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C || !C->CasinoTable || !TableData || (WaitingTable && Op!=TEXT("leave")))return;
    WaitingTable=true;InFlightRequest=++TableSequence;
    C->Interaction->ServerTableAction(C->CasinoTable,TableData->GetStringField(TEXT("hand")),Step,InFlightRequest,Op,Amount);
    RefreshTableControls();
}
bool UPersonaCasinoPanel::PointerWorld(FVector& Point,APersonaCasinoPiece*& Piece)const
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!C || (!C->CasinoTable && !PhysicalCashier) || !PC)return false;
    int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=GetCachedGeometry().GetLocalSize();if(Size.X<1 || Size.Y<1)return false;FVector Origin,Direction;
    if(!PC->DeprojectScreenPositionToWorld(TablePointer.X*X/Size.X,TablePointer.Y*Y/Size.Y,Origin,Direction) || FMath::Abs(Direction.Z)<.001f)return false;
    const AActor* Station=PhysicalCashier?static_cast<AActor*>(PhysicalCashier):static_cast<AActor*>(C->CasinoTable.Get());const float Height=PhysicalCashier?PhysicalCashier->CounterOffset.Z:82.2f;const float Distance=(Station->GetActorLocation().Z+Height-Origin.Z)/Direction.Z;if(Distance<0 || Distance>600)return false;
    Point=Station->GetActorTransform().InverseTransformPosition(Origin+Direction*Distance);Piece=nullptr;
    FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(TablePointer),false,C);if(DragPiece)Q.AddIgnoredActor(DragPiece);if(PhysicalCashier)Q.AddIgnoredActor(PhysicalCashier);
    if(GetWorld()->LineTraceSingleByChannel(Hit,Origin,Origin+Direction*600,ECC_Visibility,Q))Piece=Cast<APersonaCasinoPiece>(Hit.GetActor());return true;
}
bool UPersonaCasinoPanel::PointerClerk() const
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!C || !PC)return false;
    auto Person=PhysicalCashier?PhysicalCashier->Clerk.Get():C->CasinoTable?C->CasinoTable->Dealer.Get():nullptr;if(!Person)return false;
    const auto Size=GetCachedGeometry().GetLocalSize();int32 X,Y;PC->GetViewportSize(X,Y);FVector2D Head,Body;
    if(Size.X<1 || !PC->ProjectWorldLocationToScreen(Person->GetSocketLocation(TEXT("head")),Head) || !PC->ProjectWorldLocationToScreen(Person->GetSocketLocation(TEXT("spine_02")),Body))return false;
    Head*=Size/FVector2D(X,Y);Body*=Size/FVector2D(X,Y);return FMath::Abs(TablePointer.X-(Head.X+Body.X)*.5)<65 && TablePointer.Y>FMath::Min(Head.Y,Body.Y)-55 && TablePointer.Y<FMath::Max(Head.Y,Body.Y)+65;
}
void UPersonaCasinoPanel::TickTable(float Delta)
{
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!C || !C->CasinoTable || !TableData || !PC)return;
    if(!TableCameraPlaced){PC->SetControlRotation(C->CasinoTable->SeatView(C->CasinoSeat).Rotator());TablePointer=GetCachedGeometry().GetLocalSize()*.5f;TableCameraPlaced=true;}
    const float Width=!TableData->GetBoolField(TEXT("chosen"))?500.f:SessionControls.FindRef(TEXT("queue")) && SessionControls.FindRef(TEXT("queue"))->GetVisibility()==ESlateVisibility::Visible?900.f:TableData->GetStringField(TEXT("game"))==TEXT("draw")?760.f:700.f;
    SessionWidth->SetWidthOverride(FMath::Min(Width,GetCachedGeometry().GetLocalSize().X-32));
    if(TableData->GetStringField(TEXT("game"))==TEXT("dice")){if(CanInspect())InspectPublic=true;else if(TableData->GetIntegerField(TEXT("phase"))==0)ClearInspection();}
    TickInspection(Delta);
    FString ClockStatus=TableData->GetStringField(TEXT("status"));if(TableData->GetBoolField(TEXT("turn")) && TableData->GetBoolField(TEXT("participating")) && TableData->GetStringField(TEXT("stage"))==TEXT("Actions")){const int32 Left=FMath::Max(0,FMath::CeilToInt(TableData->GetNumberField(TEXT("deadline"))-GetWorld()->GetGameState()->GetServerWorldTimeSeconds()));ClockStatus+=FString::Printf(TEXT(" · %d:%02d"),Left/60,Left%60);}
    // The view RPC and physical actor channels may arrive in different frames.
    // Refresh local presentation readiness without waiting for another turn/RPC.
    if(auto Inspect=SessionControls.FindRef(TEXT("inspect"));Inspect && Inspect->Control){const bool Ready=CanInspect() && !TableLook;if(Inspect->Control->GetIsEnabled()!=Ready)Inspect->State(Inspect->Caption?Inspect->Caption->GetText().ToString():TEXT("Посмотреть стол"),Ready,TableData->GetStringField(TEXT("game"))==TEXT("dice")?TEXT("Дождитесь остановки костей"):TEXT("Карты ещё не открыты"));}
    if(TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetIntegerField(TEXT("duelStage"))==2 && TableData->GetBoolField(TEXT("turn"))){DuelAimSend+=Delta;if(DuelAimSend>=.1f){DuelAimSend=0;C->Interaction->ServerTableDuelAim(C->CasinoTable,TableAimDirection());}}
    APersonaCasinoPiece* Hit=nullptr;const bool OnTable=PointerWorld(TablePoint,Hit);HoverPiece=OnTable?Hit:nullptr;
    FString Hint;
    if(!TableLook && DialogKind.IsEmpty()){
        if(InspectionHit()){if(TableData->GetStringField(TEXT("game"))==TEXT("roulette")){const int32 Bet=RouletteChoiceAtPointer();if(Bet>=0)Hint=TableData->GetIntegerField(TEXT("phase"))==0?TEXT("[Ставка: ")+(Bet<=36?FString::FromInt(Bet):TArray<FString>{TEXT("красное"),TEXT("чёрное"),TEXT("чётное"),TEXT("нечётное")}[FMath::Clamp(Bet-37,0,3)])+TEXT("]"):TEXT("Ставки закрыты");}else Hint=TEXT("[Убрать просмотр]");}
        else if(PointerClerk() && (TableData->GetStringField(TEXT("game"))!=TEXT("russian") || !TableData->GetBoolField(TEXT("live")) || (TableData->GetIntegerField(TEXT("duelStage"))==2 && TableData->GetBoolField(TEXT("turn")))))Hint=TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetIntegerField(TEXT("duelStage"))==2 && TableData->GetBoolField(TEXT("turn"))?TEXT("[Выстрелить]"):TEXT("[Поговорить]");
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("DuelGun") && TableData->GetIntegerField(TEXT("phase"))==2 && TableData->GetIntegerField(TEXT("duelStage"))==0 && TableData->GetBoolField(TEXT("turn")) && !WaitingTable)Hint=TEXT("[Взять пистолет]");
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("Card") && HoverPiece->OwnerId==C->PersistentId)Hint=TableData->GetBoolField(TEXT("canPeek"))?(InspectCards?TEXT("[Положить карты]"):TEXT("[Посмотреть карты]")):TEXT("Карты сброшены");
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("Card") && (HoverPiece->PublicFace>=0 || HoverPiece->OwnerId==TEXT("HOUSE")))Hint=TEXT("[Посмотреть открытые карты]");
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("Die"))Hint=TEXT("[Посмотреть кости]");
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("Pot"))Hint=FString::Printf(TEXT("Банк · %d"),TableData->GetIntegerField(TEXT("pot")));
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->PieceRole==TEXT("Wager")){FString Name=TEXT("Ваша ставка");for(const auto& P:C->CasinoTable->VisiblePlayers)if(P.Seat==HoverPiece->Seat && P.Id!=C->PersistentId)Name=TEXT("Ставка: ")+P.Name;Hint=Name+FString::Printf(TEXT(" · %d"),HoverPiece->Amount);}
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && HoverPiece->Seat==C->CasinoSeat){if(HoverPiece->PieceRole==TEXT("InventoryTray") || HoverPiece->PieceRole==TEXT("Pocket"))Hint=FString::Printf(TEXT("Личные фишки · %d"),TableData->GetIntegerField(TEXT("inventory")));else if(HoverPiece->PieceRole==TEXT("PlayingRack") || HoverPiece->PieceRole==TEXT("Bankroll"))Hint=FString::Printf(TEXT("Игровой запас · %d"),TableData->GetIntegerField(TEXT("stack")));}
        else if(HoverPiece && HoverPiece->Table==C->CasinoTable && (HoverPiece->PieceRole==TEXT("Wheel") || HoverPiece->PieceRole==TEXT("RouletteLayout")))Hint=TEXT("[Поле рулетки]");
        else if(HintsEnabled && !(SeenHints&1) && TableData->GetBoolField(TEXT("canPeek")))Hint=TEXT("Нажмите на свои карты, чтобы посмотреть");
        else if(HintsEnabled && !(SeenHints&2))Hint=TEXT("Shift — осмотр");
    }
    if(TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetIntegerField(TEXT("duelStage"))==2 && PointerClerk() && TableResponse->GetText().ToString()==TEXT("Наведитесь на дилера"))TableFeedbackUntil=0;
    if(GetWorld()->GetTimeSeconds()>=TableFeedbackUntil)TableResponse->SetText(FText::FromString(Hint));
    if(auto At=Cast<UCanvasPanelSlot>(TableResponse->Slot)){const auto Size=GetCachedGeometry().GetLocalSize();At->SetPosition(FVector2D(FMath::Clamp(TablePointer.X+18,5.f,FMath::Max(5.f,Size.X-420)),FMath::Clamp(TablePointer.Y+24,5.f,FMath::Max(5.f,Size.Y-SessionWidth->GetCachedGeometry().GetLocalSize().Y-54))));}
    SessionStatus->SetText(FText::FromString(WaitingTable?TEXT("Ожидание ответа"):ClockStatus));SessionHint->SetText(FText::FromString(TableLook?(TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetIntegerField(TEXT("duelStage"))==2?TEXT("ЛКМ — выстрел · отпустите Shift — курсор"):TEXT("Отпустите Shift — управление столом")):TEXT("Shift — осмотр")));
    for(int32 I=0;I<ExchangeControls.Num();++I){auto B=ExchangeControls[I];const bool Show=InspectCards && TableData->GetIntegerField(TEXT("phase"))==5;B->SetVisibility(Show?ESlateVisibility::Visible:ESlateVisibility::Collapsed);if(Show){const bool Selected=TableData->GetIntegerField(TEXT("selection"))&(1<<I);B->State(Selected?TEXT("Оставить"):TEXT("Обменять"),TableData->GetBoolField(TEXT("turn")) && !WaitingTable && !TableLook,TEXT("Дождитесь своего обмена"));for(TActorIterator<APersonaCasinoPiece> Piece(GetWorld());Piece;++Piece)if(Piece->Table==C->CasinoTable && Piece->OwnerId==C->PersistentId && Piece->PieceRole==TEXT("Card") && Piece->Value==I){FVector2D At;int32 X,Y;PC->GetViewportSize(X,Y);if(PC->ProjectWorldLocationToScreen(Piece->Mesh->GetComponentLocation()-C->Camera->GetUpVector()*6,At))if(auto CardSlot=Cast<UCanvasPanelSlot>(B->Slot)){CardSlot->SetAnchors(FAnchors(0,0));CardSlot->SetPosition(At*GetCachedGeometry().GetLocalSize()/FVector2D(X,Y)+FVector2D(0,10));}break;}}}
}
FReply UPersonaCasinoPanel::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)
{
    if(!TableMode && !CashierMode)return Super::NativeOnMouseButtonDown(G,E);TablePointer=G.AbsoluteToLocal(E.GetScreenSpacePosition());
    
    if(E.GetEffectingButton()!=EKeys::LeftMouseButton || TableLook || !DialogKind.IsEmpty())return FReply::Handled();
    auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C)return FReply::Handled();
    if(TableMode && InspectionHit()){if(TableData->GetStringField(TEXT("game"))==TEXT("roulette")){const int32 Bet=RouletteChoiceAtPointer();if(Bet>=0 && TableData->GetIntegerField(TEXT("phase"))==0)TableAction(TEXT("bet"),Bet);}else if(TableData->GetStringField(TEXT("game"))!=TEXT("dice"))ClearInspection();return FReply::Handled();}
    if(TableMode && TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetIntegerField(TEXT("duelStage"))==2 && TableData->GetBoolField(TEXT("turn"))){TryDuelFire();return FReply::Handled();}
    if(PointerClerk()){if(TableMode && TableData->GetStringField(TEXT("game"))==TEXT("russian") && TableData->GetBoolField(TEXT("live")))return FReply::Handled();
        FString Reply=TEXT("Передайте купюры или фишки — я обменяю их.");
        if(!PhysicalCashier && TableData){const int32 Phase=TableData->GetIntegerField(TEXT("phase"));Reply=Phase==0?(TableData->GetBoolField(TEXT("canChoose"))?TEXT("Выберите режим, затем нажмите «Начать»."):TEXT("Нажмите «Начать», когда будете готовы.")):Phase==4?TEXT("Можем сыграть ещё, когда будете готовы."):TableData->GetStringField(TEXT("status"));}
        OpenSessionDialog(TEXT("talk"),Reply);return FReply::Handled();
    }
    APersonaCasinoPiece* Hit=nullptr;if(!PointerWorld(TablePoint,Hit) || !Hit)return FReply::Handled();
    if(TableMode && Hit->PieceRole==TEXT("RouletteLayout") && TableData->GetIntegerField(TEXT("phase"))==0){const float X=TablePoint.X-30,Y=TablePoint.Y;if(Y>=-15 && Y<=15 && X>=-50 && X<=46){const int32 Choice=X<-43.45f?0:FMath::RoundToInt((X+40)/6.9f)*3+FMath::RoundToInt((10-Y)/10.f)+1;if(Choice>=0 && Choice<=36)TableAction(TEXT("bet"),Choice);}return FReply::Handled();}
    if(TableMode && Hit->Table==C->CasinoTable && ((Hit->PieceRole==TEXT("Card") && Hit->OwnerId!=C->PersistentId && (Hit->PublicFace>=0 || Hit->OwnerId==TEXT("HOUSE"))) || Hit->PieceRole==TEXT("Die") || Hit->PieceRole==TEXT("Wheel") || Hit->PieceRole==TEXT("RouletteLayout"))){ToggleInspection(Hit->PieceRole==TEXT("Card")?Hit->OwnerId:FString());return FReply::Handled();}
    if(TableMode && Hit->Table==C->CasinoTable && Hit->PieceRole==TEXT("DuelGun") && TableData->GetIntegerField(TEXT("duelStage"))==0){TableAction(TEXT("next"));return FReply::Handled();}
    if(TableMode){if(Hit->Table==C->CasinoTable && Hit->PieceRole==TEXT("Card") && Hit->OwnerId==C->PersistentId && TableData->GetBoolField(TEXT("canPeek")))SetPeek(!InspectCards);return FReply::Handled();}
    if(WaitingTable)return FReply::Handled();
    if(Hit->Cashier==PhysicalCashier && Hit->OwnerId==C->PersistentId && (Hit->PieceRole==TEXT("CashBills") || Hit->PieceRole==TEXT("CashChips")) && Hit->Amount>0){DragPiece=Hit;Hit->LocalDragging=true;DragRevision=Step;DragEpoch=++TableSequence;SelectedAmount=FMath::Min(100,Hit->Amount);return FReply::Handled().CaptureMouse(TakeWidget());}
    return FReply::Handled();
}
FReply UPersonaCasinoPanel::NativeOnMouseButtonUp(const FGeometry& G,const FPointerEvent& E)
{
    if(!TableMode && !CashierMode)return Super::NativeOnMouseButtonUp(G,E);

    TablePointer=G.AbsoluteToLocal(E.GetScreenSpacePosition());
    if(E.GetEffectingButton()==EKeys::LeftMouseButton && DragPiece){auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());APersonaCasinoPiece* Hit=nullptr;const bool Person=PointerClerk();if(Person)TablePoint=PhysicalCashier->ClerkOffset+FVector(0,0,125);if(C && PhysicalCashier && (Person || PointerWorld(TablePoint,Hit))){WaitingTable=true;InFlightRequest=DragEpoch;C->Interaction->ServerCashierDrop(PhysicalCashier,DragRevision,InFlightRequest,DragPiece->PieceRole,SelectedAmount,TablePoint);}CancelTableDrag();return FReply::Handled().ReleaseMouseCapture();}
    return FReply::Handled();
}
FReply UPersonaCasinoPanel::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& E)
{
    if(!TableMode && !CashierMode)return Super::NativeOnMouseMove(G,E);TablePointer=G.AbsoluteToLocal(E.GetScreenSpacePosition());
return FReply::Handled();
}
FReply UPersonaCasinoPanel::NativeOnMouseWheel(const FGeometry& G,const FPointerEvent& E)
{
    if(CashierMode && DragPiece){SelectedAmount=FMath::Clamp(SelectedAmount+FMath::RoundToInt(E.GetWheelDelta())*(E.IsShiftDown()?1:10),1,FMath::Max(1,DragPiece->Amount));return FReply::Handled();}
    return Super::NativeOnMouseWheel(G,E);
}

FVector UPersonaCasinoPanel::TableAimDirection() const {auto PC=GetOwningPlayer();auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!PC || !C)return FVector::ForwardVector;if(TableLook)return C->GetControlRotation().Vector();int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=GetCachedGeometry().GetLocalSize();FVector O,D;if(Size.X>0 && PC->DeprojectScreenPositionToWorld(TablePointer.X*X/Size.X,TablePointer.Y*Y/Size.Y,O,D))return D;return C->GetControlRotation().Vector();}
void UPersonaCasinoPanel::TryDuelFire(){auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());if(!C || !C->CasinoTable || !TableData || WaitingTable)return;WaitingTable=true;InFlightRequest=++TableSequence;C->Interaction->ServerTableDuelFire(C->CasinoTable,TableData->GetStringField(TEXT("hand")),Step,InFlightRequest,TableAimDirection());RefreshTableControls();}
