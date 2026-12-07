#include "PersonaDisplay.h"
#include "PersonaPanel.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaAttributes.h"
#include "PersonaHub.h"
#include "PersonaHeists.h"
#include "PersonaHeistVehicle.h"
#include "PersonaSave.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ComboBoxString.h"
#include "Components/EditableTextBox.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ScrollBox.h"
#include "Components/SpinBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/WidgetSwitcher.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "EngineUtils.h"

namespace
{
UTextBlock* AdminText(UWidgetTree* Tree,const FString& Caption,int32 Size=15)
{
    auto T=Tree->ConstructWidget<UTextBlock>(); T->SetText(FText::FromString(Caption));
    T->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),Size));
    T->SetColorAndOpacity(FLinearColor(.86f,.89f,.91f)); T->SetAutoWrapText(true); return T;
}
FButtonStyle AdminButtonStyle()
{
    FButtonStyle S; S.SetNormal(FSlateRoundedBoxBrush(FLinearColor(.055f,.065f,.075f),4.f));
    S.SetHovered(FSlateRoundedBoxBrush(FLinearColor(.1f,.13f,.15f),4.f));
    S.SetPressed(FSlateRoundedBoxBrush(FLinearColor(.15f,.19f,.22f),4.f));
    S.SetNormalPadding(FMargin(14,10)); S.SetPressedPadding(FMargin(14,10)); return S;
}
void StyleEdit(UEditableTextBox* Edit)
{
    auto S=Edit->GetWidgetStyle();S.SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));
    S.SetForegroundColor(FLinearColor(.9f,.92f,.94f));S.SetFocusedForegroundColor(FLinearColor::White);
    S.SetBackgroundColor(FLinearColor::White);S.SetPadding(FMargin(12,10));
    S.SetBackgroundImageNormal(FSlateRoundedBoxBrush(FLinearColor(.025f,.032f,.04f),4.f));
    S.SetBackgroundImageHovered(FSlateRoundedBoxBrush(FLinearColor(.04f,.05f,.06f),4.f));
    S.SetBackgroundImageFocused(FSlateRoundedBoxBrush(FLinearColor(.05f,.065f,.08f),4.f));Edit->SetWidgetStyle(S);
}
}
void UPersonaAdminButton::Setup(UPersonaPanel* InPanel,const FString& Caption,const FString& InAction,const FString& InArgument,int32 InValue)
{
    Panel=InPanel;Action=InAction;Argument=InArgument;Value=InValue;
    auto B=WidgetTree->ConstructWidget<UButton>();B->SetStyle(AdminButtonStyle());
    CastChecked<UButtonSlot>(B->AddChild(AdminText(WidgetTree,Caption)))->SetHorizontalAlignment(HAlign_Fill);WidgetTree->RootWidget=B;
    B->OnClicked.AddDynamic(this,&ThisClass::Click);
}
void UPersonaAdminButton::Click(){if(Panel)Panel->AdminClick(Action,Argument,Value);}

void UPersonaPanel::BuildAdmin(UCanvasPanel* Canvas)
{
    AdminFrame=WidgetTree->ConstructWidget<UBorder>();AdminFrame->SetBrushColor(FLinearColor(.009f,.013f,.018f,1));AdminFrame->SetPadding(FMargin(24));
    auto FrameSlot=Canvas->AddChildToCanvas(AdminFrame);FrameSlot->SetAnchors(FAnchors(.5f,.5f));FrameSlot->SetAlignment(FVector2D(.5f,.5f));FrameSlot->SetSize(FVector2D(1120,780));FrameSlot->SetZOrder(30);
    auto Body=WidgetTree->ConstructWidget<UVerticalBox>();AdminFrame->SetContent(Body);
    Body->AddChild(AdminText(WidgetTree,TEXT("PERSONA  /  АДМИНИСТРАТОР"),25));
    Body->AddChildToVerticalBox(AdminText(WidgetTree,TEXT("` / ё — открыть и закрыть · Esc — закрыть · Доступ у владельца сектора"),13))->SetPadding(FMargin(0,6,0,8));
    auto Notice=AdminText(WidgetTree,TEXT("Действия меняют текущий сектор и сохраняются. Бессмертие, полёт и остановка таймера действуют до выхода."),13);Notice->SetColorAndOpacity(FLinearColor(.66f,.73f,.78f));Body->AddChildToVerticalBox(Notice)->SetPadding(FMargin(0,0,0,12));
    AdminStatus=AdminText(WidgetTree,TEXT(""),14);Body->AddChildToVerticalBox(AdminStatus)->SetPadding(FMargin(0,0,0,12));
    auto TargetRow=WidgetTree->ConstructWidget<UHorizontalBox>();Body->AddChildToVerticalBox(TargetRow)->SetPadding(FMargin(0,0,0,14));
    TargetRow->AddChildToHorizontalBox(AdminText(WidgetTree,TEXT("Игрок для действий:  ")))->SetVerticalAlignment(VAlign_Center);
    AdminPlayers=WidgetTree->ConstructWidget<UComboBoxString>();AdminPlayers->AddOption(TEXT("Я"));AdminPlayers->SetSelectedIndex(0);TargetRow->AddChildToHorizontalBox(AdminPlayers)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
    auto Tabs=WidgetTree->ConstructWidget<UHorizontalBox>();Body->AddChildToVerticalBox(Tabs)->SetPadding(FMargin(0,0,0,16));
    AdminPages=WidgetTree->ConstructWidget<UWidgetSwitcher>();Body->AddChildToVerticalBox(AdminPages)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
    auto Button=[&](UVerticalBox* Page,const FString& Caption,const FString& Action,const FString& Argument=FString(),int32 Value=0)
    {
        auto B=CreateWidget<UPersonaAdminButton>(GetOwningPlayer());B->Setup(this,Caption,Action,Argument,Value);Page->AddChildToVerticalBox(B)->SetPadding(FMargin(0,0,0,7));return B;
    };
    auto Page=[&](const FString& Caption)
    {
        const int32 Index=AdminPages->GetChildrenCount();auto B=CreateWidget<UPersonaAdminButton>(GetOwningPlayer());B->Setup(this,Caption,TEXT("page"),TEXT(""),Index);Tabs->AddChildToHorizontalBox(B)->SetPadding(FMargin(0,0,8,0));
        auto Scroll=WidgetTree->ConstructWidget<UScrollBox>();auto Column=WidgetTree->ConstructWidget<UVerticalBox>();Scroll->AddChild(Column);AdminPages->AddChild(Scroll);return Column;
    };
    auto P=Page(TEXT("Игроки"));
    Button(P,TEXT("Восстановить здоровье, силы, еду и воду / оживить"),TEXT("heal"));
    Button(P,TEXT("Бессмертие: включить / выключить"),TEXT("god"));
    Button(P,TEXT("Заморозить / восстановить расход сил, еды и воды"),TEXT("vitals"));
    Button(P,TEXT("Полёт сквозь стены: включить / выключить · WASD, Space / Ctrl"),TEXT("fly"));
    Button(P,TEXT("Получить 25 урона"),TEXT("damage"));
    Button(P,TEXT("Переместить выбранного игрока ко мне"),TEXT("bring"));
    Button(P,TEXT("Переместиться к выбранному игроку"),TEXT("goto"));
    Button(P,TEXT("Переместить выбранного игрока к лифту текущей локации"),TEXT("teleport"),TEXT("lift"));
    Button(P,TEXT("Переместить выбранного игрока к терминалу хаба"),TEXT("teleport"),TEXT("terminal"));

    Menu=Page(TEXT("Предметы"));
    Menu->AddChildToVerticalBox(AdminText(WidgetTree,TEXT("Все предметы каталога, включая купюры, динамит и три тестовые детали верстака. Если слоты заняты, предмет появится рядом на свободном полу.")))->SetPadding(FMargin(0,0,0,12));
    ItemSearch=WidgetTree->ConstructWidget<UEditableTextBox>();ItemSearch->SetHintText(FText::FromString(TEXT("Найти предмет по названию")));StyleEdit(ItemSearch);Menu->AddChildToVerticalBox(ItemSearch)->SetPadding(FMargin(0,0,0,8));ItemSearch->OnTextChanged.AddDynamic(this,&ThisClass::SearchItems);
    ItemList=WidgetTree->ConstructWidget<UComboBoxString>();Menu->AddChildToVerticalBox(ItemList)->SetPadding(FMargin(0,0,0,8));
    Menu->AddChild(AdminText(WidgetTree,TEXT("Количество (1–9999)"),13));
    ItemQuantity=WidgetTree->ConstructWidget<USpinBox>();ItemQuantity->SetMinValue(1);ItemQuantity->SetMaxValue(9999);ItemQuantity->SetDelta(1);ItemQuantity->SetMinFractionalDigits(0);ItemQuantity->SetMaxFractionalDigits(0);ItemQuantity->SetValue(1);ItemQuantity->SetForegroundColor(FLinearColor::Black);Menu->AddChildToVerticalBox(ItemQuantity)->SetPadding(FMargin(0,0,0,10));
    AddButton(Menu,TEXT("Выдать выбранный предмет"))->OnClicked.AddDynamic(this,&ThisClass::GiveItem);
    AddButton(Menu,TEXT("Выдать патроны для выбранного оружия"))->OnClicked.AddDynamic(this,&ThisClass::GiveAmmo);
    Button(Menu,TEXT("Выдать 1000 купюр для теста казино"),TEXT("give"),TEXT("/Game/Persona/Progression/DA_Banknote.DA_Banknote"),1000);
    Button(Menu,TEXT("Выдать 1 динамит для теста банка"),TEXT("give"),TEXT("/Game/Persona/Heists/DA_Dynamite.DA_Dynamite"),1);
    Button(Menu,TEXT("Выдать тиски — деталь стройки"),TEXT("give"),TEXT("/Game/Persona/Progression/DA_WB_1.DA_WB_1"),1);
    Button(Menu,TEXT("Выдать столешницу — деталь казино"),TEXT("give"),TEXT("/Game/Persona/Progression/DA_WB_2.DA_WB_2"),1);
    Button(Menu,TEXT("Выдать основание — тестовая третья деталь"),TEXT("give"),TEXT("/Game/Persona/Progression/DA_WB_3.DA_WB_3"),1);
    Button(Menu,TEXT("Очистить инвентарь выбранного игрока (подтвердить повторным нажатием)"),TEXT("clear_inventory"));
    SearchItems(FText::GetEmpty());

    P=Page(TEXT("Испытания"));
    P->AddChildToVerticalBox(AdminText(WidgetTree,TEXT("Принять — выбрать задание без подхода к терминалу. Запустить — собрать подключённых игроков на лифте и отправить после загрузки. Третье испытание остаётся недоступным.")))->SetPadding(FMargin(0,0,0,12));
    AdminTrials=WidgetTree->ConstructWidget<UComboBoxString>();P->AddChildToVerticalBox(AdminTrials)->SetPadding(FMargin(0,0,0,12));
    Button(P,TEXT("Принять выбранное испытание"),TEXT("accept"));
    Button(P,TEXT("Запустить выбранное испытание и отправить группу"),TEXT("start"));
    Button(P,TEXT("Собрать всех живых участников на платформе"),TEXT("gather"));
    Button(P,TEXT("Нажать лифт / вернуться обычным вывозом"),TEXT("lift"));
    Button(P,TEXT("Завершить текущую волну / зачистить текущих противников"),TEXT("kill_npcs"));
    Button(P,TEXT("Снять перерыв между волнами / ожидание леса"),TEXT("skip_wait"));
    Button(P,TEXT("Прервать испытание и вернуть группу БЕЗ ДОБЫЧИ"),TEXT("abort"));

    P=Page(TEXT("Машины"));
    P->AddChildToVerticalBox(AdminText(WidgetTree,TEXT("Автомобиль появляется на свободной опоре рядом с выбранным игроком. В хабе действует лимит четырёх машин. Занятую машину нельзя удалить.")))->SetPadding(FMargin(0,0,0,12));
    Button(P,TEXT("Создать незапертую машину"),TEXT("spawn_car"),TEXT("unlocked"));
    Button(P,TEXT("Создать запертую машину для теста взлома"),TEXT("spawn_car"),TEXT("locked"));
    AdminCars=WidgetTree->ConstructWidget<UComboBoxString>();P->AddChildToVerticalBox(AdminCars)->SetPadding(FMargin(0,6,0,12));
    Button(P,TEXT("Переместить игрока к выбранной машине"),TEXT("car_goto"));
    Button(P,TEXT("Отпереть машину и завершить взлом"),TEXT("car_unlock"));
    Button(P,TEXT("Восстановить вертикальное положение и остановить"),TEXT("car_reset"));
    Button(P,TEXT("Остановить двигатель, нейтраль и ручник"),TEXT("car_stop"));
    Button(P,TEXT("Удалить пустую машину (повторное нажатие)"),TEXT("car_delete"));

    P=Page(TEXT("Сценарии"));
    Button(P,TEXT("Банк: изучить камеры, тревогу и слабого кассира"),TEXT("recon"),TEXT(""),7);
    Button(P,TEXT("Банк: сбросить разведку"),TEXT("recon"),TEXT(""),0);
    Button(P,TEXT("Банк: поднять тревогу"),TEXT("alarm"));
    Button(P,TEXT("Банк: открыть хранилище сотрудником"),TEXT("vault"),TEXT("open"));
    Button(P,TEXT("Банк: взорванное состояние хранилища"),TEXT("vault"),TEXT("breach"));
    Button(P,TEXT("Банк / поезд: вызвать подкрепление"),TEXT("police"));
    Button(P,TEXT("Банк: включить оцепление"),TEXT("cordon"));
    Button(P,TEXT("Банк / поезд: остановить / продолжить таймер"),TEXT("clock"));
    Button(P,TEXT("Банк / поезд: добавить 60 секунд до полиции"),TEXT("time"),TEXT(""),60);
    Button(P,TEXT("Банк / поезд: приблизить полицию на 60 секунд"),TEXT("time"),TEXT(""),-60);
    Button(P,TEXT("Поезд: остановить состав у переезда"),TEXT("train_stop"));
    Button(P,TEXT("Поезд: показать номер ящика с динамитом"),TEXT("train_hint"));
    Button(P,TEXT("Казино: закрыть 5 побед для проверки выдачи у дилера"),TEXT("casino_wins"));
    Button(P,TEXT("Казино: сбросить текущую партию и прогресс побед"),TEXT("casino_reset"));
    Button(P,TEXT("Верстак: сбросить постройку и доставленные детали"),TEXT("workbench_reset"));

    P=Page(TEXT("Сервер"));
    Button(P,TEXT("Сохранить текущий сектор"),TEXT("save"));
    Button(P,TEXT("Создать 1 NPC рядом"),TEXT("spawn_npc"),TEXT(""),1);
    Button(P,TEXT("Создать 5 NPC рядом"),TEXT("spawn_npc"),TEXT(""),5);
    Button(P,TEXT("Приостановить / продолжить ИИ"),TEXT("ai"));
    Button(P,TEXT("Удалить свободные предметы в радиусе 10 м (повторное нажатие)"),TEXT("cleanup"));
    Status=AdminText(WidgetTree,TEXT(""),13);P->AddChild(Status);
    Players=WidgetTree->ConstructWidget<UVerticalBox>();P->AddChild(Players);
    P->AddChild(AdminText(WidgetTree,TEXT("КОНСОЛЬ · Enter — выполнить · ↑ / ↓ — история"),15));
    ConsoleOutput=AdminText(WidgetTree,TEXT(""),12);P->AddChild(ConsoleOutput);
    ConsoleInput=WidgetTree->ConstructWidget<UEditableTextBox>();ConsoleInput->SetHintText(FText::FromString(TEXT("Например: stat fps")));StyleEdit(ConsoleInput);ConsoleInput->OnTextCommitted.AddDynamic(this,&ThisClass::CommitConsole);P->AddChild(ConsoleInput);
    AddButton(P,TEXT("Выполнить команду"))->OnClicked.AddDynamic(this,&ThisClass::RunConsole);
    auto Close=CreateWidget<UPersonaAdminButton>(GetOwningPlayer());Close->Setup(this,TEXT("Закрыть  ·  ` / ё / Esc"),TEXT("close"));Body->AddChildToVerticalBox(Close)->SetPadding(FMargin(0,16,0,0));
    AdminFrame->SetVisibility(ESlateVisibility::Collapsed);
}
int32 UPersonaPanel::AdminPlayerId() const
{
    const int32 I=AdminPlayers?AdminPlayers->GetSelectedIndex():0;
    return AdminPlayerIds.IsValidIndex(I)?AdminPlayerIds[I]:-1;
}
void UPersonaPanel::AdminClick(const FString& Action,const FString& Argument,int32 Value)
{
    auto PC=Cast<APersonaPlayerController>(GetOwningPlayer());if(!PC || !PC->IsHost())return;
    if(Action==TEXT("page")){AdminPages->SetActiveWidgetIndex(Value);return;}
    if(Action==TEXT("close")){PC->CloseOverlays();return;}
    FString Arg=Argument;
    if(Action==TEXT("accept") || Action==TEXT("start"))
    {const int32 I=AdminTrials->GetSelectedIndex();if(!AdminTrialIds.IsValidIndex(I))return;Arg=AdminTrialIds[I];}
    if(Action.StartsWith(TEXT("car_")))
    {const int32 I=AdminCars->GetSelectedIndex();if(!AdminCarIds.IsValidIndex(I)){PC->AdminResult=TEXT("Выберите машину в списке.");return;}Arg=AdminCarIds[I];}
    const bool Confirm=Action==TEXT("abort") || Action==TEXT("cleanup") || Action==TEXT("clear_inventory") || Action==TEXT("car_delete") || Action==TEXT("casino_reset") || Action==TEXT("workbench_reset");
    const FString Key=Action+Arg+FString::FromInt(AdminPlayerId());
    if(Confirm && (AdminConfirm!=Key || FPlatformTime::Seconds()>AdminConfirmUntil))
    {AdminConfirm=Key;AdminConfirmUntil=FPlatformTime::Seconds()+5;PC->AdminResult=TEXT("Для подтверждения нажмите эту же кнопку ещё раз в течение 5 секунд.");return;}
    AdminConfirm.Reset();PC->ServerAdminAction(Action,Arg,Value,AdminPlayerId());
}
void UPersonaPanel::UpdateAdmin(const FGeometry& Geometry,float Delta)
{
    auto PC=Cast<APersonaPlayerController>(GetOwningPlayer());if(!PC || !PC->IsPanelOpen() || !AdminFrame)return;
    if(auto S=Cast<UCanvasPanelSlot>(AdminFrame->Slot)){const auto Size=Geometry.GetLocalSize();S->SetSize(FVector2D(FMath::Min(1120.f,float(Size.X)-40),FMath::Min(800.f,float(Size.Y)-40)));}
    AdminRefresh+=Delta;if(AdminRefresh<.25f)return;AdminRefresh=0;
    FString Roster;TArray<APersonaCharacter*> Characters;
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && !I->bOffline && I->GetPlayerState())Characters.Add(*I);
    Characters.Sort([](const auto& A,const auto& B){return A.GetPlayerState()->GetPlayerId()<B.GetPlayerState()->GetPlayerId();});
    for(auto C:Characters)Roster+=FString::FromInt(C->GetPlayerState()->GetPlayerId())+C->GetPlayerState()->GetPlayerName()+TEXT(";");
    if(Roster!=AdminRoster)
    {
        const int32 Previous=AdminPlayerId();AdminRoster=Roster;AdminPlayers->ClearOptions();AdminPlayerIds.Reset();AdminPlayers->AddOption(TEXT("Я (владелец сектора)"));AdminPlayerIds.Add(-1);
        for(auto C:Characters)if(C!=PC->GetPawn()){AdminPlayerIds.Add(C->GetPlayerState()->GetPlayerId());AdminPlayers->AddOption(PersonaDisplayName(C->GetPlayerState()->GetPlayerName()));}
        const int32 Selected=AdminPlayerIds.IndexOfByKey(Previous);AdminPlayers->SetSelectedIndex(FMath::Max(0,Selected));
    }
    if(AdminTrialIds.IsEmpty())if(auto D=APersonaTrialDirector::Get(GetWorld()))for(auto T:D->Trials)if(T && T->bAvailable){AdminTrialIds.Add(T->TrialId.ToString());AdminTrials->AddOption(T->DisplayName.ToString());}
    if(AdminTrials->GetSelectedIndex()<0 && !AdminTrialIds.IsEmpty())AdminTrials->SetSelectedIndex(0);
    FString CarRoster;TArray<APersonaHeistVehicle*> Cars;for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I){Cars.Add(*I);CarRoster+=I->VehicleId;}
    if(CarRoster!=AdminCarRoster)
    {
        const int32 Old=AdminCars->GetSelectedIndex();const FString Id=AdminCarIds.IsValidIndex(Old)?AdminCarIds[Old]:FString();AdminCarRoster=CarRoster;AdminCarIds.Reset();AdminCars->ClearOptions();
        for(auto Car:Cars){AdminCarIds.Add(Car->VehicleId);AdminCars->AddOption(Car->VehicleId.Left(8)+(Car->Owned?TEXT(" · хаб"):TEXT(" · испытание")));}
        if(!Cars.IsEmpty())AdminCars->SetSelectedIndex(FMath::Max(0,AdminCarIds.IndexOfByKey(Id)));
    }
    auto C=Cast<APersonaCharacter>(PC->GetPawn());for(auto Other:Characters)if(Other->GetPlayerState()->GetPlayerId()==AdminPlayerId())C=Other;
    FString Info;
    if(C && C->GetVitals())Info=FString::Printf(TEXT("Здоровье %.0f · вода %.0f · бессмертие %s · полёт %s · расход %s"),C->GetVitals()->GetHealth(),C->Water,C->bAdminGod?TEXT("вкл"):TEXT("выкл"),C->bAdminFly?TEXT("вкл"):TEXT("выкл"),C->bAdminFreezeVitals?TEXT("заморожен"):TEXT("обычный"));
    if(auto D=APersonaTrialDirector::Get(GetWorld()))Info+=TEXT("\nИспытание: ")+D->Run.TrialId.ToString()+FString::Printf(TEXT(" · фаза %d · лифт %d"),int32(D->Run.Phase),int32(D->Run.Lift));
    if(auto H=APersonaHeistDirector::Get(GetWorld());H && H->State.Initialized)Info+=FString::Printf(TEXT(" · время %.0f с%s"),H->State.Elapsed,H->bAdminFreezeClock?TEXT(" (стоп)"):TEXT(""));
    AdminStatus->SetText(FText::FromString(Info+TEXT("\n")+PC->AdminResult));
}
