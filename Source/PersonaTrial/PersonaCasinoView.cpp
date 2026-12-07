#include "PersonaCasinoTables.h"
#include "PersonaDisplay.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "GameFramework/GameStateBase.h"

namespace {
float TableNow(UWorld* W){return W->GetGameState()->GetServerWorldTimeSeconds();}
FString ModeName(FName G){return G==TEXT("holdem")?TEXT("Техасский холдем"):G==TEXT("draw")?TEXT("Покер с обменом"):G==TEXT("blackjack")?TEXT("Блэкджек"):G==TEXT("dice")?TEXT("Кости"):G==TEXT("roulette")?TEXT("Рулетка"):TEXT("Русская рулетка");}
}
void UPersonaInteraction::ServerTableAction_Implementation(APersonaCasinoTable* T,const FString& H,int32 R,int64 Q,const FString& Op,int32 N)
{if(T)T->Request(Cast<APersonaCharacter>(GetOwner()),H,R,Q,FName(*Op),N);}
void UPersonaInteraction::ServerTablePeek_Implementation(APersonaCasinoTable* T,bool Show)
{if(T)T->Peek(Cast<APersonaCharacter>(GetOwner()),Show);}
void APersonaCasinoTable::Peek(APersonaCharacter* C,bool Show)
{
    auto P=C?Player(C->PersistentId):nullptr;if(!HasAuthority() || !P || C->CasinoTable!=this || !C->IsAlive())return;
    C->CasinoPeeking=Show && P->InRound && !P->Fold && !P->Cards.IsEmpty();C->ForceNetUpdate();
}
FString APersonaCasinoTable::InteractionStage() const
{
    if(TableNow(GetWorld())<PresentationEnd || Record.DiceRollRemaining>0 || (Record.DuelStage>0 && Record.DuelStage!=2))return TEXT("Executing");
    if(Record.Phase==0)return Record.ModeChosen?FString(TEXT("Waiting")):FString(TEXT("Choosing"));
    if(Record.Phase==1)return TEXT("Dealing");if(Record.Phase==2 || Record.Phase==5)return TEXT("Actions");
    if(Record.Phase==3)return TEXT("Revealing");return TEXT("Settled");
}
FTransform APersonaCasinoTable::SeatView(int32 Seat) const
{
    if(CameraViews.IsValidIndex(Seat))return CameraViews[Seat]*GetActorTransform();
    const FVector At=Seats[FMath::Clamp(Seat,0,Seats.Num()-1)]+FVector(0,0,88);
    return FTransform((FVector(0,0,90)-At).Rotation(),GetActorTransform().TransformPosition(At));
}
FVector APersonaCasinoTable::RestHand(int32 Seat,int32 Side) const
{return RestHands.IsValidIndex(Seat*2+Side)?GetActorTransform().TransformPosition(RestHands[Seat*2+Side]):GetActorTransform().TransformPosition(CardPoint(Seat)+Facing(Seat).RotateVector(FVector(Side?35:-35,35,0)));}
void APersonaCasinoTable::Request(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 RequestId,FName Op,int32 Amount)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || C->CasinoTable!=this)return;
    auto P=Player(C->PersistentId);if(!P)return;
    if(RequestId<=P->LastRequest){SendView(C);return;}P->LastRequest=RequestId;
    if(Op==TEXT("leave")){Leave(C);return;}
    if(Op==TEXT("queue")){if(P->InRound || Record.Phase==0 || Record.Phase==4){SendView(C,TEXT("Участие подтверждается перед следующей партией"));return;}P->WantsNext=!P->WantsNext;++Record.Revision;Save();SendView(C);return;}
    const bool Lobby=Record.Phase==0 && !P->Ready && (Op==TEXT("start") || Op==TEXT("ready") || Op==TEXT("buyin")) && InRevision>=Record.Revision-8 && InRevision<=Record.Revision;
    if(Hand!=Record.Round || (InRevision!=Record.Revision && !Lobby)){SendView(C,TEXT("Состояние стола обновилось"));return;}
    if(TableNow(GetWorld())<PresentationEnd || Record.DiceRollRemaining>0 || (Record.DuelStage>0 && Record.DuelStage!=2)){SendView(C,TEXT("Дождитесь завершения действия"));return;}
    if(Op==TEXT("again")){if(Record.Phase!=4){SendView(C,TEXT("Партия ещё не завершена"));return;}Finish();SendView(C);return;}
    if(Op==TEXT("choose"))
    {
        if(Kind!=TEXT("Cards") || Record.Phase!=0 || Record.Players.ContainsByPredicate([](const auto& X){return X.Ready && !X.Bot;})){SendView(C,TEXT("Режим нельзя менять во время партии"));return;}
        if(Kind==TEXT("Cards") && (Amount<0 || Amount>1)){SendView(C,TEXT("Такого режима здесь нет"));return;}
        if(Kind==TEXT("Cards"))Record.Game=Amount==0?TEXT("holdem"):TEXT("draw");
        Record.ModeChosen=true;++Record.Revision;Save();SendView(C);return;
    }
    if(Op==TEXT("start"))
    {
        if(Record.Phase!=0 || !Record.ModeChosen || P->Ready){SendView(C,P->Ready?TEXT("Вы уже готовы"):TEXT("Сначала выберите режим"));return;}
        if(IsPoker() && P->Reserved==0)
        {
            if(Amount<100 || Amount>1000 || CountChips(C)<Amount){SendView(C,TEXT("Нужно от 100 фишек для входа"));return;}
            Action(C,Hand,Record.Revision,TEXT("buyin"),Amount);P=Player(C->PersistentId);
            if(!P || !P->Reserved){SendView(C,TEXT("Не удалось внести фишки"));return;}
        }
        Action(C,Hand,Record.Revision,TEXT("ready"));SendView(C);return;
    }
    if(Op==TEXT("buyin") && (Amount<(P->Reserved?1:100) || Amount>1000-P->Reserved || CountChips(C)<Amount)){SendView(C,TEXT("Недостаточно фишек для взноса"));return;}
    if(Op==TEXT("raise") && (!CanRaise(*P) || Amount<=Record.CurrentBet || Amount>P->Contribution+P->Reserved || (Amount<MinimumRaise() && Amount!=P->Contribution+P->Reserved))){SendView(C,FString::Printf(TEXT("Минимум %d или ва-банк"),MinimumRaise()));return;}
    const int32 Before=Record.Revision;Action(C,Hand,Lobby?Record.Revision:InRevision,Op,Amount);
    if(Record.Revision!=Before)
    {
        if(auto Current=Player(C->PersistentId);Current && Op!=TEXT("fold") && Op!=TEXT("raise") && Op!=TEXT("call") && Op!=TEXT("Card")){Current->LastAction=Op==TEXT("fold")?TEXT("Пас"):Op==TEXT("raise")?FString::Printf(TEXT("Повышение до %d"),Amount):Op==TEXT("call")?(Current->Contribution?TEXT("Уравнял"):TEXT("Чек")):Op==TEXT("hit")?TEXT("Взял карту"):Op==TEXT("stand")?TEXT("Хватит"):Op==TEXT("exchange")?TEXT("Обменял карты"):Op==TEXT("roll")?TEXT("Бросает кости"):FString();++Current->LastActionSequence;}
        if(Op!=TEXT("Card") && Op!=TEXT("bet") && Op!=TEXT("buyin"))PresentationEnd=TableNow(GetWorld())+.75f;
        if(Op==TEXT("call") || Op==TEXT("stand"))MulticastGesture(C,Op==TEXT("stand")?TEXT("PlayerStand"):TEXT("PlayerTap"));
        Save();
    }
    if(C->CasinoTable==this)SendView(C,Record.Revision==Before?TEXT("Сейчас это действие недоступно"):FString());
}
void APersonaCasinoTable::SendView(APersonaCharacter* C,const FString& Feedback)
{
    if(!HasAuthority() || !C || C->CasinoTable!=this || !C->IsAlive())return;auto P=Player(C->PersistentId);if(!P)return;
    auto D=MakeShared<FJsonObject>();D->SetStringField(TEXT("hand"),Record.Round);D->SetStringField(TEXT("request"),LexToString(P->LastRequest));D->SetStringField(TEXT("feedback"),Feedback);
    D->SetStringField(TEXT("game"),Record.Game.ToString().ToLower());D->SetStringField(TEXT("kind"),Kind.ToString().ToLower());D->SetStringField(TEXT("modeName"),ModeName(Record.Game));D->SetStringField(TEXT("stage"),InteractionStage());
    const bool Busy=TableNow(GetWorld())<PresentationEnd || Record.DiceRollRemaining>0 || (Record.DuelStage>0 && Record.DuelStage!=2),Live=Record.Phase==1 || Record.Phase==2 || Record.Phase==3 || Record.Phase==5,Turn=Record.Players.IsValidIndex(Record.Turn) && Record.Players[Record.Turn].Id==P->Id;
    const int32 Call=FMath::Min(P->Reserved,FMath::Max(0,Record.CurrentBet-P->Contribution));
    D->SetNumberField(TEXT("phase"),Record.Phase);D->SetNumberField(TEXT("call"),Call);D->SetNumberField(TEXT("min"),MinimumRaise());D->SetNumberField(TEXT("max"),P->Contribution+P->Reserved);D->SetNumberField(TEXT("stack"),IsPoker()?P->Reserved:CountChips(C));D->SetNumberField(TEXT("inventory"),CountChips(C));D->SetNumberField(TEXT("pot"),Record.Pot);D->SetNumberField(TEXT("betChoice"),P->BetChoice);D->SetNumberField(TEXT("selection"),P->Selection);D->SetNumberField(TEXT("outcome"),P->Outcome);D->SetNumberField(TEXT("payout"),P->LastPayout);
    D->SetBoolField(TEXT("turn"),Turn);D->SetBoolField(TEXT("chosen"),Record.ModeChosen);D->SetBoolField(TEXT("live"),Live);D->SetBoolField(TEXT("participating"),P->InRound && !P->Fold);D->SetBoolField(TEXT("canPeek"),P->InRound && !P->Fold && !P->Cards.IsEmpty());D->SetBoolField(TEXT("queued"),P->WantsNext);D->SetNumberField(TEXT("deadline"),Deadline);
    FString StateText=Record.Phase==0?(Record.ModeChosen?P->Ready?TEXT("Ожидание участников"):P->WantsNext?TEXT("Вы записаны · нажмите «Начать» для участия"):TEXT("Нажмите «Начать», когда будете готовы"):TEXT("Выберите игру")):Record.Phase==1?TEXT("Дилер раздаёт карты"):Record.Phase==3?TEXT("Вскрытие карт"):Record.Phase==4?(P->InRound?(P->Outcome>0?TEXT("Победа"):P->Outcome<0?TEXT("Проигрыш"):TEXT("Ничья")):TEXT("Раздача завершена")):!P->InRound?TEXT("Идёт партия · вы наблюдаете"):Turn?(Record.Phase==5?TEXT("Выберите карты для обмена и подтвердите"):TEXT("Ваш ход")):TEXT("Ход другого участника");
    if(Busy)StateText=TEXT("Дождитесь завершения действия");if(!Busy && (Record.Phase==2 || Record.Phase==5) && !Turn){if(Record.Players.IsValidIndex(Record.Turn))StateText=(!P->InRound?TEXT("Наблюдение · ход: "):TEXT("Ход: "))+PersonaDisplayName(Record.Players[Record.Turn].Name);}D->SetStringField(TEXT("status"),StateText);
    if(Record.Phase==4 && P->InRound){const int32 Net=P->LastPayout-P->Spent;StateText=(P->Outcome>0?FString(TEXT("Победа")):P->Outcome<0?FString(TEXT("Проигрыш")):FString(TEXT("Ничья")))+(Net?FString::Printf(TEXT(" · %s%d фишек"),Net>0?TEXT("+"):TEXT("−"),FMath::Abs(Net)):TEXT(" · ставка возвращена"));D->SetStringField(TEXT("status"),StateText);}
    if(Record.DiceRollRemaining>0){StateText=Record.DiceOwner==P->Id?TEXT("Ваши кости катятся"):TEXT("Участник бросает кости");D->SetStringField(TEXT("status"),StateText);}
    if(Record.Phase==1){if(Record.Game==TEXT("dice"))StateText=TEXT("Приготовьтесь к броску");else if(Record.Game==TEXT("roulette"))StateText=TEXT("Ставки приняты");else if(Record.Game==TEXT("russian"))StateText=TEXT("Дилер готовится к дуэли");D->SetStringField(TEXT("status"),StateText);}
    if(Record.Phase==3){if(Record.Game==TEXT("dice"))StateText=TEXT("Кости катятся");else if(Record.Game==TEXT("blackjack"))StateText=TEXT("Дилер открывает карты");else if(Record.Game==TEXT("russian"))StateText=TEXT("Дуэль завершена");D->SetStringField(TEXT("status"),StateText);}
    D->SetBoolField(TEXT("canChoose"),Kind==TEXT("Cards"));D->SetNumberField(TEXT("duelStage"),Record.DuelStage);D->SetNumberField(TEXT("contributed"),P->Contribution);D->SetNumberField(TEXT("currentBet"),Record.CurrentBet);
    D->SetNumberField(TEXT("wheelResult"),Record.Revealed && !Record.Results.IsEmpty() && Record.Game==TEXT("roulette")?Record.Results[0]:-1);
    if(Record.Game==TEXT("roulette") && Record.Phase>=3 && !Record.Results.IsEmpty())
    {
        const int32 N=Record.Results[0];const TArray<int32> Reds={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36};
        const FString Number=FString::Printf(TEXT("%d · %s"),N,N==0?TEXT("ноль"):Reds.Contains(N)?TEXT("красное"):TEXT("чёрное"));
        StateText=Record.Phase==3?TEXT("Колесо вращается"):Number+TEXT(" · ")+StateText;D->SetStringField(TEXT("status"),StateText);
    }
    if(Record.Game==TEXT("dice") && Record.Phase==4 && P->InRound)
    {
        const int32 Index=int32(P-Record.Players.GetData());
        if(Record.Results.IsValidIndex(3+Index*2))StateText+=FString::Printf(TEXT(" · %d : %d"),Record.Results[2+Index*2]+Record.Results[3+Index*2],Record.Results[0]+Record.Results[1]);D->SetStringField(TEXT("status"),StateText);
    }
    if(Record.Game==TEXT("russian"))
    {
        if(Record.Phase==0)StateText=TEXT("Поражение в дуэли означает гибель персонажа");
        else if(P->ExecutionLeft>0)StateText=TEXT("Проигрыш · дилер стреляет");
        else if(Record.Phase==2){const bool Own=Record.DuelOwner==P->Id;
            const TArray<FString> States={Turn?TEXT("Ваш ход · возьмите пистолет"):TEXT("Ход другого участника"),Own?TEXT("Берёте пистолет"):TEXT("Игрок берёт пистолет"),Own?TEXT("Наведитесь на дилера · ЛКМ"):TEXT("Игрок целится в дилера"),Record.DuelFired?(Record.DuelPending>0?TEXT("Попадание"):TEXT("Осечка")):TEXT("Выстрел"),TEXT("Пистолет возвращается на стол"),TEXT("Дилер берёт пистолет"),TEXT("Дилер целится"),Record.DuelFired?(Record.DuelPending<0?TEXT("Дилер выстрелил"):TEXT("У дилера осечка")):TEXT("Дилер нажимает на спуск"),TEXT("Дилер кладёт пистолет")};
            StateText=States[FMath::Clamp(Record.DuelStage,0,8)];
        }
        D->SetStringField(TEXT("status"),StateText);
    }
    TArray<TSharedPtr<FJsonValue>> Actions;
    auto Add=[&](const TCHAR* Id,const FString& Label,bool Enabled,const FString& Why,int32 Value=0){auto A=MakeShared<FJsonObject>();A->SetStringField(TEXT("id"),Id);A->SetStringField(TEXT("label"),Label);A->SetBoolField(TEXT("enabled"),Enabled && !Busy);A->SetStringField(TEXT("reason"),Busy?TEXT("Дождитесь анимации"):Enabled?FString():Why);A->SetNumberField(TEXT("value"),Value);Actions.Add(MakeShared<FJsonValueObject>(A));};
    const bool Acting=Turn && P->InRound && !P->Fold && Record.Phase==2;
    const FString Why=Record.Phase==0?TEXT("Партия ещё не началась"):!P->InRound?TEXT("Вы наблюдаете эту партию"):!Turn?TEXT("Ход другого участника"):TEXT("Дождитесь раздачи");
    if(Kind==TEXT("Cards"))Add(TEXT("choose"),TEXT("Выбрать игру"),Record.Phase==0 && !Record.Players.ContainsByPredicate([](const auto& X){return X.Ready;}),TEXT("Режим уже зафиксирован для партии"));
    Add(TEXT("start"),P->Ready?TEXT("Готов"):TEXT("Начать"),Record.Phase==0 && Record.ModeChosen && !P->Ready && (IsPoker()?P->Reserved>0 || CountChips(C)>=100:CountChips(C)>=10),!Record.ModeChosen?TEXT("Сначала выберите игру"):P->Ready?TEXT("Вы уже подтвердили участие"):TEXT("Не хватает фишек · обмен в кассе"),IsPoker()?100:10);
    if(IsPoker()){
        Add(TEXT("fold"),TEXT("Пас"),Acting,Why);Add(TEXT("call"),Call?FString::Printf(TEXT("Уравнять %d"),Call):TEXT("Чек"),Acting,Why);
        Add(TEXT("raise"),TEXT("Повысить до"),Acting && CanRaise(*P),Acting?TEXT("Повышение больше недоступно в этом круге"):Why,MinimumRaise());
        if(Record.Game==TEXT("draw"))Add(TEXT("exchange"),TEXT("Обменять"),Turn && Record.Phase==5,Record.Phase==5?TEXT("Обмен другого участника"):TEXT("Сейчас не этап обмена"));
    }else if(Record.Game==TEXT("blackjack")){Add(TEXT("hit"),TEXT("Взять карту"),Acting,Why);Add(TEXT("stand"),TEXT("Хватит"),Acting,Why);}
    else if(Record.Game==TEXT("dice"))Add(TEXT("roll"),TEXT("Бросить кости"),Acting,Why);
    else if(Record.Game==TEXT("russian"))Add(TEXT("next"),TEXT("Взять пистолет"),Acting && Record.DuelStage==0,Record.DuelStage==2?TEXT("Наведитесь на дилера и нажмите ЛКМ"):Why);
    if(Live && !P->InRound)Add(TEXT("queue"),P->WantsNext?TEXT("Не участвовать"):TEXT("Участвовать в следующей"),true,FString());
    if(Record.Phase==4){Add(TEXT("again"),TEXT("Новая партия"),true,FString());}
    D->SetArrayField(TEXT("actions"),Actions);
    TArray<TSharedPtr<FJsonValue>> Results;for(const auto& Other:Record.Players)if(Other.InRound){auto R=MakeShared<FJsonObject>();R->SetStringField(TEXT("name"),PersonaDisplayName(Other.Name));R->SetStringField(TEXT("result"),Other.Outcome>0?TEXT("Победа"):Other.Outcome<0?TEXT("Проигрыш"):TEXT("Возврат"));R->SetNumberField(TEXT("payout"),Other.LastPayout);Results.Add(MakeShared<FJsonValueObject>(R));}D->SetArrayField(TEXT("results"),Results);
    FString Text;FJsonSerializer::Serialize(D,TJsonWriterFactory<>::Create(&Text));C->Interaction->ClientCasino(TEXT("table:")+FString::FromInt(TableIndex),Record.Revision,TEXT("table014|")+Text,{TEXT("session015")});SentViews.Add(P->Id,Record.Revision);
}
void APersonaCasinoTable::Collect(APersonaCharacter* C)
{if(auto P=C?Player(C->PersistentId):nullptr;P && P->Pending>0){const int32 Before=P->Pending;Claim(C);if(P->Pending!=Before)Save();}}
