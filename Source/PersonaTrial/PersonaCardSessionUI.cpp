#include "PersonaProgression.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/VerticalBoxSlot.h"
#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/HorizontalBox.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/EditableTextBox.h"
#include "Styling/CoreStyle.h"
#include "Dom/JsonObject.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"

namespace {
UTextBlock* Words(UWidgetTree* Tree,const FString& S,int32 Size=16){auto T=Tree->ConstructWidget<UTextBlock>();T->SetText(FText::FromString(S));T->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),Size));T->SetAutoWrapText(true);return T;}
FString Rules(const FString& G){
 if(G==TEXT("holdem"))return TEXT("Две личные карты и пять общих. Соберите лучшую комбинацию из пяти карт.\nБлайнды 5/10. «Повысить» задаёт общую сумму вашей ставки в этом круге.\n«Уравнять» добавляет недостающие фишки; «Чек» пропускает ставку, «Пас» сбрасывает карты.\nВа-банк ограничен фишками в вашей стойке. Взнос на стол — 100–1000.");
 if(G==TEXT("draw"))return TEXT("Пять личных карт. Торговля, один обмен выбранных карт, ещё один круг торговли, вскрытие.\nПри просмотре карт кнопка под каждой картой выбирает её для обмена. Затем нажмите «Обменять».\n«Повысить» — общая сумма ставки в текущем круге. Взнос на стол — 100–1000.");
 if(G==TEXT("blackjack"))return TEXT("Наберите ближе к 21, не превышая 21. Картинки — 10, туз — 1 или 11.\n«Взять карту» — ещё одна карта. «Хватит» — завершить набор. Дилер добирает до 17.\nСтавка 10. Победа возвращает 20, ничья — 10. Без разделения и удвоения.");
 if(G==TEXT("dice"))return TEXT("Вы и дилер бросаете по две кости. Большая сумма выигрывает, равенство возвращает ставку.\nСтавка 10. Нажмите «Бросить кости» в свой ход.");
 if(G==TEXT("roulette"))return TEXT("Выберите число 0–36, цвет или чётность, затем подтвердите участие.\nСтавка 10. Число выплачивает 36 ставок, цвет и чётность — 2 ставки. Ноль не относится к цвету и чётности.");
 return TEXT("В свой ход возьмите пистолет. Наведитесь на дилера и нажмите ЛКМ.\nПосле выстрела оружие возвращается на стол, затем стреляет дилер. Осечка передаёт ход. Попадание по дилеру приносит победу, попадание по игроку означает гибель. Ставка 10.");}
}
void UPersonaCasinoPanel::RefreshTableControls()
{
 if(!TableMode || !TableData || !SessionBar)return;const FString Game=TableData->GetStringField(TEXT("game"));
 if(!SessionActionRow || ControlsGame!=Game){
  ControlsGame=Game;SessionControls.Reset();SessionContainers.Reset();TableButtons.Reset();auto Rows=Cast<UVerticalBox>(SessionBar->GetContent());while(Rows->GetChildrenCount()>3)Rows->RemoveChildAt(3);
  SessionActionRow=WidgetTree->ConstructWidget<UHorizontalBox>();Rows->AddChildToVerticalBox(SessionActionRow)->SetHorizontalAlignment(HAlign_Center);SessionUtilityRow=WidgetTree->ConstructWidget<UHorizontalBox>();Rows->AddChildToVerticalBox(SessionUtilityRow)->SetHorizontalAlignment(HAlign_Center);
  auto Button=[&](const FString& Id,const FString& Label){auto B=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());B->Setup(this,Label,Id);const bool Utility=Id==TEXT("choose") || Id==TEXT("start") || Id==TEXT("queue") || Id==TEXT("inspect") || Id==TEXT("again") || Id==TEXT("rules") || Id==TEXT("leave");if(Id==TEXT("call") || Id==TEXT("queue") || Id==TEXT("inspect")){auto Width=WidgetTree->ConstructWidget<USizeBox>();Width->SetWidthOverride(Id==TEXT("call")?180.f:Id==TEXT("inspect")?220.f:330.f);Width->SetContent(B);SessionContainers.Add(Id,Width);(Utility?SessionUtilityRow:SessionActionRow)->AddChildToHorizontalBox(Width);}else {(Utility?SessionUtilityRow:SessionActionRow)->AddChildToHorizontalBox(B);SessionContainers.Add(Id,B);}SessionControls.Add(Id,B);TableButtons.Add(B);};
  if(TableData->GetBoolField(TEXT("canChoose")))Button(TEXT("choose"),TEXT("Выбрать игру"));Button(TEXT("start"),TEXT("Начать"));
  if(Game==TEXT("holdem") || Game==TEXT("draw")){Button(TEXT("fold"),TEXT("Пас"));Button(TEXT("call"),TEXT("Чек"));Button(TEXT("raise"),TEXT("Повысить до"));if(Game==TEXT("draw"))Button(TEXT("exchange"),TEXT("Обменять"));}
  else if(Game==TEXT("blackjack")){Button(TEXT("hit"),TEXT("Взять карту"));Button(TEXT("stand"),TEXT("Хватит"));}
  else if(Game==TEXT("dice"))Button(TEXT("roll"),TEXT("Бросить кости"));
  else if(Game==TEXT("russian"))Button(TEXT("next"),TEXT("Сделать ход"));
  else Button(TEXT("bet"),TEXT("Выбрать ставку"));
  auto FundingLabel=WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(),TEXT("FundingLabel"));FundingLabel->SetText(FText::FromString(TEXT("Взнос")));FundingLabel->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));SessionActionRow->AddChildToHorizontalBox(FundingLabel)->SetVerticalAlignment(VAlign_Center);
  TableAmount=WidgetTree->ConstructWidget<UEditableTextBox>();auto AmountStyle=TableAmount->GetWidgetStyle();AmountStyle.SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));AmountStyle.SetBackgroundColor(FSlateColor(FLinearColor(.12f,.13f,.14f)));TableAmount->SetWidgetStyle(AmountStyle);TableAmount->SetForegroundColor(FLinearColor(.94f,.95f,.96f));TableAmount->SetText(FText::FromString(TEXT("100")));TableAmount->SetHintText(FText::FromString(TEXT("Сумма")));auto Size=WidgetTree->ConstructWidget<USizeBox>();Size->SetWidthOverride(86);Size->SetContent(TableAmount);SessionActionRow->AddChildToHorizontalBox(Size)->SetVerticalAlignment(VAlign_Center);
  Button(TEXT("queue"),TEXT("Участвовать в следующей"));Button(TEXT("inspect"),TEXT("Посмотреть стол"));Button(TEXT("again"),TEXT("Новая партия"));Button(TEXT("rules"),TEXT("Правила"));Button(TEXT("leave"),TEXT("Встать"));
 }
 const int32 Phase=TableData->GetIntegerField(TEXT("phase"));const bool Chosen=TableData->GetBoolField(TEXT("chosen"));
 SessionMode->SetText(FText::FromString(!Chosen?FString():TableData->GetStringField(TEXT("modeName"))+(Phase==0?FString::Printf(TEXT(" · Фишки %d"),TableData->GetIntegerField(TEXT("stack"))?TableData->GetIntegerField(TEXT("stack")):TableData->GetIntegerField(TEXT("inventory"))):FString::Printf(TEXT(" · Фишки %d · Банк %d"),TableData->GetIntegerField(TEXT("stack")),TableData->GetIntegerField(TEXT("pot"))))));
 if(Game==TEXT("roulette") && Chosen){const int32 Bet=TableData->GetIntegerField(TEXT("betChoice"));SessionMode->SetText(FText::FromString(TableData->GetStringField(TEXT("modeName"))+TEXT(" · Ставка 10: ")+(Bet<=36?FString::FromInt(Bet):TArray<FString>{TEXT("красное"),TEXT("чёрное"),TEXT("чётное"),TEXT("нечётное")}[FMath::Clamp(Bet-37,0,3)])));}
 for(const auto& Entry:SessionControls){const FString Id=Entry.Key;auto B=Entry.Value;const bool Base=Id==TEXT("rules") || Id==TEXT("leave");
  const bool GameAction=Id==TEXT("fold") || Id==TEXT("call") || Id==TEXT("raise") || Id==TEXT("exchange") || Id==TEXT("hit") || Id==TEXT("stand") || Id==TEXT("roll") || Id==TEXT("next");B->SetVisibility(Base || (Id==TEXT("choose") && Phase==0) || (Chosen && Phase==0 && (Id==TEXT("start") || Id==TEXT("bet"))) || (Chosen && Phase>0 && Phase!=4 && GameAction) || (Phase==4 && (Id==TEXT("inspect") || Id==TEXT("again")))?ESlateVisibility::Visible:ESlateVisibility::Collapsed);
  if(Id==TEXT("queue"))B->SetVisibility(TableData->GetArrayField(TEXT("actions")).ContainsByPredicate([](const auto& A){return A->AsObject()->GetStringField(TEXT("id"))==TEXT("queue");})?ESlateVisibility::Visible:ESlateVisibility::Collapsed);
  if(Id==TEXT("inspect"))B->SetVisibility(Game==TEXT("russian") || Game==TEXT("dice") || Phase==0?ESlateVisibility::Collapsed:ESlateVisibility::Visible);
  if(auto Container=SessionContainers.Find(Id))(*Container)->SetVisibility(B->GetVisibility());
  if(!Base)B->State(B->Caption?B->Caption->GetText().ToString():Id,false,TEXT("Сейчас недоступно"));
  else B->State(Id==TEXT("leave")?TEXT("Встать"):TEXT("Правила"),!TableLook,FString());
 }
 for(const auto& Value:TableData->GetArrayField(TEXT("actions"))){auto A=Value->AsObject();const FString Id=A->GetStringField(TEXT("id"));if(auto Found=SessionControls.Find(Id))(*Found)->State(A->GetStringField(TEXT("label")),A->GetBoolField(TEXT("enabled")) && !WaitingTable && !TableLook,WaitingTable?TEXT("Ожидание ответа сервера"):A->GetStringField(TEXT("reason")));}
 if(auto Bet=SessionControls.Find(TEXT("bet")))(*Bet)->State(TEXT("Выбрать ставку"),Phase==0 && !WaitingTable && !TableLook,TEXT("Ставка уже принята"));
 if(auto Inspect=SessionControls.Find(TEXT("inspect"))){const FString Label=Game==TEXT("holdem")?TEXT("Карты стола"):Game==TEXT("blackjack")?TEXT("Карты дилера"):Game==TEXT("dice")?TEXT("Посмотреть кости"):Game==TEXT("roulette")?TEXT("Поле рулетки"):TEXT("Открытые карты");(*Inspect)->State(Label,CanInspect() && !TableLook,Game==TEXT("dice")?TEXT("Дождитесь броска"):TEXT("Карты ещё не открыты"));}
 const bool Poker=Game==TEXT("holdem") || Game==TEXT("draw");const bool Funding=Phase==0 && TableData->GetIntegerField(TEXT("stack"))==0;TableAmount->GetParent()->SetVisibility(Poker && Chosen && Phase!=4 && (Phase>0 || Funding)?ESlateVisibility::Visible:ESlateVisibility::Collapsed);
 if(auto Label=WidgetTree->FindWidget(TEXT("FundingLabel")))Label->SetVisibility(Poker && Chosen && Funding?ESlateVisibility::Visible:ESlateVisibility::Collapsed);
 const FString AmountContext=Phase==0?TEXT("buyin"):TEXT("raise");if(AmountMode!=AmountContext){AmountMode=AmountContext;TableAmount->SetText(FText::FromString(FString::FromInt(Phase==0?100:TableData->GetIntegerField(TEXT("min")))));}
 if(!TableAmount->HasKeyboardFocus()){
  const int32 Min=Phase==0?100:FMath::Min(TableData->GetIntegerField(TEXT("min")),FMath::Max(1,TableData->GetIntegerField(TEXT("max"))));int32 Value=FCString::Atoi(*TableAmount->GetText().ToString());if(Value<Min)Value=Min;TableAmount->SetText(FText::FromString(FString::FromInt(Value)));
 }
 TableAmount->SetIsEnabled(!WaitingTable && !TableLook && (Phase==0 || (Phase==2 && TableData->GetBoolField(TEXT("turn")))));
 TableAmount->SetToolTipText(FText::FromString(Phase==0?TEXT("Взнос на стол: 100–1000 фишек"):TEXT("Общая сумма вашей ставки в текущем круге")));
 if(ExchangeControls.IsEmpty())for(int32 I=0;I<5;++I){auto B=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());B->Setup(this,TEXT("Обменять"),TEXT("Card"),I);auto At=SessionCanvas->AddChildToCanvas(B);At->SetAnchors(FAnchors(.5,.67));At->SetAlignment(FVector2D(.5,0));At->SetPosition(FVector2D((I-2)*105,0));At->SetAutoSize(true);B->SetVisibility(ESlateVisibility::Collapsed);ExchangeControls.Add(B);}
}
void UPersonaCasinoPanel::OpenSessionDialog(const FString& Kind,const FString& Text)
{
 if(!SessionDialog)return;DialogKind=Kind;DialogButtons.Reset();DialogBody->ClearChildren();SessionDialog->SetVisibility(ESlateVisibility::Visible);
 auto Button=[&](const FString& Label,const FString& Op,int32 N=0){auto B=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());B->Setup(this,Label,Op,N);DialogBody->AddChildToVerticalBox(B);DialogButtons.Add(B);};
 if(Kind==TEXT("choose")){
  if(TableData->GetStringField(TEXT("kind"))==TEXT("cards")){DialogBody->AddChildToVerticalBox(Words(WidgetTree,TEXT("Две личные карты и пять общих. Четыре круга торговли.")));Button(TEXT("Техасский холдем"),TEXT("select_mode"),0);DialogBody->AddChildToVerticalBox(Words(WidgetTree,TEXT("Пять личных карт, один обмен и два круга торговли.")));Button(TEXT("Покер с обменом"),TEXT("select_mode"),1);}
  else{const FString Game=TableData->GetStringField(TEXT("game"));DialogBody->AddChildToVerticalBox(Words(WidgetTree,Game==TEXT("blackjack")?TEXT("Наберите ближе к 21, не превышая 21. Вы играете против дилера."):Game==TEXT("dice")?TEXT("Две кости у вас и дилера. Большая сумма выигрывает."):Game==TEXT("roulette")?TEXT("Ставка на число, цвет или чётность."):TEXT("Поочерёдные ходы с дилером. Поражение стоит жизни.")));Button(TableData->GetStringField(TEXT("modeName")),TEXT("select_mode"),0);}
 }else if(Kind==TEXT("rules")){const FString G=TableData->GetStringField(TEXT("game"));DialogBody->AddChildToVerticalBox(Words(WidgetTree,Rules(G)));DialogBody->AddChildToVerticalBox(Words(WidgetTree,G==TEXT("dice")?TEXT("Кости увеличиваются автоматически во время броска. Shift — осмотреться."):G==TEXT("russian")?TEXT("Shift — осмотреться. ЛКМ по дилеру — выстрел, когда оружие в руке."):G==TEXT("roulette")?TEXT("Выберите ячейку увеличенного поля перед началом. Shift — осмотреться."):TEXT("ЛКМ по своим картам — посмотреть или положить. Shift — осмотреться. Esc — закрыть просмотр или это окно."),15));}
 else if(Kind==TEXT("results"))for(const auto& V:TableData->GetArrayField(TEXT("results"))){auto R=V->AsObject();DialogBody->AddChildToVerticalBox(Words(WidgetTree,R->GetStringField(TEXT("name"))+TEXT(" · ")+R->GetStringField(TEXT("result"))+FString::Printf(TEXT(" · %d фишек"),R->GetIntegerField(TEXT("payout")))));}
 else if(Kind==TEXT("bet")){for(int32 I=0;I<4;++I)Button(TArray<FString>{TEXT("Красное"),TEXT("Чёрное"),TEXT("Чётное"),TEXT("Нечётное")}[I],TEXT("select_bet"),37+I);DialogBody->AddChildToVerticalBox(Words(WidgetTree,TEXT("Число 0–36")));auto Number=WidgetTree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(),TEXT("RouletteNumber"));auto Style=Number->GetWidgetStyle();Style.SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));Style.SetBackgroundColor(FSlateColor(FLinearColor(.12f,.13f,.14f)));Number->SetWidgetStyle(Style);Number->SetForegroundColor(FLinearColor(.94f,.95f,.96f));Number->SetText(FText::FromString(FString::FromInt(FMath::Clamp(TableData->GetIntegerField(TEXT("betChoice")),0,36))));DialogBody->AddChildToVerticalBox(Number);Button(TEXT("Выбрать число"),TEXT("select_number_bet"));}
 else{DialogBody->AddChildToVerticalBox(Words(WidgetTree,Text));if(Kind==TEXT("leave"))Button(TEXT("Встать и завершить участие"),TEXT("confirm_leave"));}
 Button(TEXT("Закрыть"),TEXT("close_dialog"));
}
bool UPersonaCasinoPanel::SessionBack()
{
 if(!DialogKind.IsEmpty()){DialogKind.Reset();SessionDialog->SetVisibility(ESlateVisibility::Collapsed);return true;}
 if(InspectCards){SetPeek(false);return true;}
 if(InspectPublic && (!TableData || TableData->GetStringField(TEXT("game"))!=TEXT("dice"))){ClearInspection();return true;}
 if(TableLook){SetTableLook(false);return true;}return false;
}
void UPersonaCasinoPanel::SessionAction(const FString& Op,int32 Value)
{
 if(Op==TEXT("close_dialog")){if(!DialogKind.IsEmpty())SessionBack();return;}
 if(Op==TEXT("leave")){if(CashierMode){Close();return;}if(TableData->GetBoolField(TEXT("live")) && TableData->GetBoolField(TEXT("participating"))){OpenSessionDialog(TEXT("leave"),TEXT("Ваши карты будут сброшены. Уже сделанные ставки останутся в банке. Ва-банк продолжит участвовать в расчёте."));return;}SetPeek(false);TableAction(TEXT("leave"));return;}
 if(Op==TEXT("confirm_leave")){SessionBack();SetPeek(false);TableAction(TEXT("leave"));return;}
 if(Op==TEXT("inspect") || Op==TEXT("bet")){ToggleInspection();return;}
 if(Op==TEXT("choose") || Op==TEXT("rules") || Op==TEXT("results")){OpenSessionDialog(Op);return;}
 if(Op==TEXT("select_mode")){SessionBack();TableAction(TEXT("choose"),Value);return;}
 if(Op==TEXT("select_bet")){SessionBack();TableAction(TEXT("bet"),Value);return;}
 if(Op==TEXT("select_number_bet")){auto Number=Cast<UEditableTextBox>(WidgetTree->FindWidget(TEXT("RouletteNumber")));int32 Choice=0;if(!Number || !LexTryParseString(Choice,*Number->GetText().ToString()) || Choice<0 || Choice>36){if(Number)Number->SetError(FText::FromString(TEXT("Введите число от 0 до 36")));return;}SessionBack();TableAction(TEXT("bet"),Choice);return;}
 if(WaitingTable || TableLook)return;
 if(Op==TEXT("raise") || Op==TEXT("start"))Value=TableAmount?FCString::Atoi(*TableAmount->GetText().ToString()):100;
 TableAction(Op,Value);
}
int32 UPersonaCasinoPanel::PaintParticipants(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const
{
 auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn());auto PC=GetOwningPlayer();if(!C || !C->CasinoTable || !PC)return Layer;int32 X,Y;PC->GetViewportSize(X,Y);const auto Size=G.GetLocalSize();
 for(const auto& P:C->CasinoTable->VisiblePlayers)if(C->CasinoTable->Phase>0 && P.Seated && P.InRound && P.Seat!=C->CasinoSeat){FVector2D At;const auto World=C->CasinoTable->GetActorTransform().TransformPosition(C->CasinoTable->WagerPoint(P.Seat)+FVector(0,0,20));if(!PC->ProjectWorldLocationToScreen(World,At))continue;At*=Size/FVector2D(X,Y);if(At.X<0 || At.X>Size.X || At.Y<0 || At.Y>Size.Y-155)continue;FString S=P.Name;if((C->CasinoTable->Phase==2 || C->CasinoTable->Phase==5) && P.Seat==C->CasinoTable->TurnSeat)S+=TEXT(" · ход");else if(P.Fold)S+=TEXT(" · пас");else if(P.AllIn)S+=TEXT(" · ва-банк");if(!P.LastAction.IsEmpty())S+=TEXT("\n")+P.LastAction;
  FSlateDrawElement::MakeText(Out,Layer+1,G.ToPaintGeometry(FVector2D(210,40),FSlateLayoutTransform(At-FVector2D(70,0))),S,FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),14),ESlateDrawEffect::None,P.Seat==C->CasinoTable->TurnSeat?FLinearColor::White:FLinearColor(.72,.74,.75));
 }return Layer+1;
}
