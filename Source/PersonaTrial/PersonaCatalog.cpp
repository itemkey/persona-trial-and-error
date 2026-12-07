#include "PersonaCatalog.h"
#include "PersonaInteraction.h"

UPersonaItemCatalog* UPersonaItemCatalog::Get()
{
    return LoadObject<UPersonaItemCatalog>(nullptr,TEXT("/Game/Persona/Items/DA_ItemCatalog.DA_ItemCatalog"));
}
UPersonaItemDefinition* UPersonaItemCatalog::Find(const FString& Path) const
{
    for(const auto& Item:Items) if(Item.ToSoftObjectPath().ToString()==Path) return Item.LoadSynchronous();
    return nullptr;
}
FString UPersonaItemCatalog::SearchKey(FString Text)
{
    Text=Text.ToLower();
    for(auto& C:Text) { if(C>=0x0410 && C<=0x042f) C+=0x20;else if(C==0x0401) C=0x0435; }
    return Text.Replace(TEXT("ё"),TEXT("е")).TrimStartAndEnd();
}
FString UPersonaItemCatalog::Properties(const UPersonaItemDefinition& Item)
{
    switch(Item.UseKind)
    {
        case EPersonaUseKind::Food:return FString::Printf(TEXT("Восстанавливает сытость: +%.0f"),Item.UseAmount);
        case EPersonaUseKind::Water:return FString::Printf(TEXT("Восстанавливает воду: +%.0f"),Item.UseAmount);
        case EPersonaUseKind::Health:return FString::Printf(TEXT("Восстанавливает здоровье: +%.0f ХП"),Item.UseAmount);
        default:return Item.bShotgun ? TEXT("Оружие. Совместимые патроны: 12 калибр.") : FString();
    }
}

#include "PersonaCatalog.h"
#include "PersonaFramework.h"
#include "PersonaPanel.h"
#include "PersonaCharacter.h"
#include "PersonaHub.h"
#include "PersonaProgression.h"
#include "PersonaHeists.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/TextBlock.h"
#include "Components/EditableTextBox.h"
#include "Components/WrapBox.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "EngineUtils.h"

int32 PersonaCatalog::Rank(const UPersonaTrialDefinition* T)
{
    if(!T)return 100;if(!T->bAvailable)return 99;if(T->DifficultyRank>=0)return T->DifficultyRank;
    const TArray<FName> Order={TEXT("Shooting"),TEXT("SurvivalAgility"),TEXT("Casino"),TEXT("Construction"),TEXT("Bank"),TEXT("TrainHeist")};
    const int32 Index=Order.IndexOfByKey(T->TrialId);return Index<0?90:Index;
}
bool PersonaCatalog::ResourceQuery(const FString& Q)
{return Q==TEXT("оружие") || Q==TEXT("патроны") || Q==TEXT("деньги") || Q==TEXT("фишки") || Q==TEXT("динамит") || Q==TEXT("верстак") || Q==TEXT("еда") || Q==TEXT("вода") || Q==TEXT("лечение");}
bool PersonaCatalog::Matches(const UPersonaItemDefinition* Item,const FString& Q)
{
    if(!Item)return false;
    if(Q==TEXT("еда"))return Item->UseKind==EPersonaUseKind::Food;
    if(Q==TEXT("вода"))return Item->UseKind==EPersonaUseKind::Water;
    if(Q==TEXT("лечение"))return Item->UseKind==EPersonaUseKind::Health;
    if(Q==TEXT("оружие"))return Item->bShotgun || Item->CatalogTags.Contains(TEXT("Weapon"));
    if(Q==TEXT("патроны"))
    {
        if(Item->CatalogTags.Contains(TEXT("Ammo")))return true;
        if(auto Catalog=UPersonaItemCatalog::Get())for(auto Ref:Catalog->Items)if(auto Gun=Ref.LoadSynchronous();Gun && Gun->Ammunition.ToSoftObjectPath().ToString()==Item->GetPathName())return true;
        return false;
    }
    if(Q==TEXT("деньги"))return Item->bBanknote;
    if(Q==TEXT("фишки"))return Item->bCasinoChip;
    if(Q==TEXT("динамит"))return Item->bDynamite;
    if(Q==TEXT("верстак"))return Item->AssemblyPart>0;
    return UPersonaItemCatalog::SearchKey(Item->DisplayName.ToString()).Contains(Q);
}
void UPersonaResourceLink::Setup(UPersonaPanel* InPanel,const FString& Caption,const FString& Search)
{
    Panel=InPanel;Query=Search;auto B=WidgetTree->ConstructWidget<UButton>();
    FButtonStyle S;S.SetNormal(FSlateRoundedBoxBrush(FLinearColor(.07f,.1f,.12f),3.f));S.SetHovered(FSlateRoundedBoxBrush(FLinearColor(.13f,.19f,.22f),3.f));S.SetPressed(FSlateRoundedBoxBrush(FLinearColor(.2f,.25f,.28f),3.f));S.SetNormalPadding(FMargin(2,0));S.SetPressedPadding(FMargin(2,0));B->SetStyle(S);
    auto T=WidgetTree->ConstructWidget<UTextBlock>();T->SetText(FText::FromString(Caption));T->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),14));T->SetColorAndOpacity(FLinearColor(.85f,.93f,.96f));B->AddChild(T);WidgetTree->RootWidget=B;B->OnClicked.AddDynamic(this,&ThisClass::Click);
}
void UPersonaResourceLink::Click(){if(Panel)Panel->FollowResource(Query);}
void UPersonaPanel::FollowResource(const FString& Query)
{
    SearchHistory.Emplace(TrialSearch->GetText().ToString(),SelectedTrial);if(SearchHistory.Num()>32)SearchHistory.RemoveAt(0);
    TrialSearch->SetText(FText::FromString(Query));RebuildTrials();
}
void UPersonaPanel::SearchBack()
{
    if(SearchHistory.IsEmpty())return;const auto Previous=SearchHistory.Pop();TrialSearch->SetText(FText::FromString(Previous.Key));RebuildTrials();if(TrialIds.Contains(Previous.Value))SelectTrial(Previous.Value);
}
void UPersonaPanel::SearchClear(){TrialSearch->SetText(FText::GetEmpty());RebuildTrials();}
void UPersonaPanel::RebuildPreparation()
{
    if(!PreparationLinks)return;PreparationLinks->ClearChildren();
    auto D=APersonaTrialDirector::Get(GetWorld());auto T=D?D->FindTrial(SelectedTrial):nullptr;if(!T){PreparationText->SetText(FText::GetEmpty());ResourceSummary->SetText(FText::GetEmpty());return;}
    const auto Id=T->TrialId;FString Text=T->Preparation.ToString();TArray<FString> Topics;for(auto Topic:T->PreparationTopics)Topics.Add(Topic.ToString());
    if(Text.IsEmpty())
    {
        if(Id==TEXT("Construction")){Text=TEXT("Для зачистки этажей нужны оружие и совместимые патроны. Понадобятся оружие и боезапас; бесплатного комплекта здесь нет. Стартовое оружие здесь не выдаётся.");Topics={TEXT("оружие"),TEXT("патроны")};}
        else if(Id==TEXT("Casino")){Text=TEXT("Для игры нужны физические фишки: купите их в кассе за деньги, затем займите место за столом. Посещение казино свободное.");Topics={TEXT("фишки"),TEXT("деньги")};}
        else if(Id==TEXT("Bank")){Text=TEXT("Разведка: приходите без оружия. Нападение: подготовьте оружие и патроны; разведка задержит тревогу, а динамит заменит открытие хранилища сотрудником. Купюры нужно физически вывезти.");Topics={TEXT("оружие"),TEXT("патроны"),TEXT("динамит")};}
        else if(Id==TEXT("TrainHeist")){Text=TEXT("Нужны оружие и патроны для боя. Инструменты вскрытия входят в задание. Угоните машину, остановите поезд и вывезите динамит; свою машину оставьте в хабе.");Topics={TEXT("оружие"),TEXT("патроны"),TEXT("динамит")};}
        else if(Id==TEXT("Shooting")){Text=TEXT("Начальный источник оружия: дробовики и патроны уже лежат у площадки прибытия. Подберите снаряжение, пройдите волны и вывезите добычу.");Topics={TEXT("оружие"),TEXT("патроны")};}
        else if(Id==TEXT("SurvivalAgility")){Text=TEXT("В начале выдаётся карта. Подготовьте воду и еду, исследуйте лес и возвращайтесь на лифте до гибели. При провале переносимые вещи теряются.");Topics={TEXT("вода"),TEXT("еда")};}
        else Text=TEXT("Это испытание появится позже. Обойти его повтором другой детали нельзя.");
    }
    int32 Guns=0,Ammo=0;
    for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && !I->bOffline && I->IsAlive())for(auto P:I->Interaction->Slots)if(P && P->Definition){if(PersonaCatalog::Matches(P->Definition,TEXT("оружие")))++Guns;if(PersonaCatalog::Matches(P->Definition,TEXT("патроны")))Ammo+=P->Quantity;}
    if(Id==TEXT("Construction") || Id==TEXT("Bank") || Id==TEXT("TrainHeist"))Text+=FString::Printf(TEXT("\nУ участников: оружие %d · запас патронов %d. Недостаток подготовки не запрещает отправление."),Guns,Ammo);
    PreparationText->SetVisibility(ESlateVisibility::Collapsed);PreparationLinks->SetInnerSlotPadding(FVector2D(2,4));
    TArray<FString> Words;Text.ReplaceInline(TEXT("\n"),TEXT(" "));Text.ParseIntoArray(Words,TEXT(" "),true);
    for(const auto& Word:Words)
    {
        FString Clean=UPersonaItemCatalog::SearchKey(Word);for(const FString Mark:{FString(TEXT(".")),FString(TEXT(",")),FString(TEXT(":")),FString(TEXT(";"))})Clean.ReplaceInline(*Mark,TEXT(""));
        FString Query;
        if(Clean.StartsWith(TEXT("оруж")))Query=TEXT("оружие");else if(Clean.StartsWith(TEXT("патрон")))Query=TEXT("патроны");else if(Clean.StartsWith(TEXT("купюр")) || Clean==TEXT("деньги"))Query=TEXT("деньги");else if(Clean.StartsWith(TEXT("фишк")))Query=TEXT("фишки");else if(Clean.StartsWith(TEXT("динамит")))Query=TEXT("динамит");else if(Topics.Contains(Clean))Query=Clean;
        if(!Query.IsEmpty()){auto Link=CreateWidget<UPersonaResourceLink>(GetOwningPlayer());Link->Setup(this,Word,Query);PreparationLinks->AddChildToWrapBox(Link);}
        else{auto Label=WidgetTree->ConstructWidget<UTextBlock>();Label->SetText(FText::FromString(Word));Label->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),14));PreparationLinks->AddChildToWrapBox(Label);}
    }
    const FString Query=UPersonaItemCatalog::SearchKey(TrialSearch->GetText().ToString());FString Summary;
    if(PersonaCatalog::ResourceQuery(Query))
    {
        Summary=TEXT("ГДЕ ПОЛУЧИТЬ: ")+Query+TEXT("\n");
        if(auto Catalog=UPersonaItemCatalog::Get())for(auto Ref:Catalog->Items)if(auto Item=Ref.LoadSynchronous();PersonaCatalog::Matches(Item,Query))Summary+=Item->DisplayName.ToString()+TEXT(" · ");
        if(Query==TEXT("верстак")){if(auto P=APersonaProgression::Get(GetWorld()))Summary+=TEXT("\n")+P->Status();}
        if(Query==TEXT("фишки"))Summary+=TEXT("\nКасса казино: обмен купюр на фишки 1:1, без бесплатной выдачи.");
    }
    ResourceSummary->SetText(FText::FromString(Summary));
}
