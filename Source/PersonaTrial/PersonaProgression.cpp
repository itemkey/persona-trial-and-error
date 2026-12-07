#include "PersonaProgression.h"
#include "GameFramework/GameStateBase.h"
#include "Framework/Application/SlateApplication.h"
#include "Components/ButtonSlot.h"
#include "PersonaCasinoTables.h"
#include "PersonaHeistVehicle.h"
#include "PersonaHeists.h"
#include "PersonaHub.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaWeapon.h"
#include "PersonaLoot.h"
#include "PersonaSave.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VerticalBox.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/TextBlock.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Blueprint/WidgetTree.h"
#include "Styling/CoreStyle.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundBase.h"

namespace
{
const TCHAR* Kit=TEXT("/Game/Persona/Progression/");
UPersonaItemDefinition* Item(int32 Part)
{ return LoadObject<UPersonaItemDefinition>(nullptr,*FString::Printf(TEXT("%sDA_WB_%d.DA_WB_%d"),Kit,Part,Part)); }
UPersonaItemDefinition* Cash()
{ return LoadObject<UPersonaItemDefinition>(nullptr,TEXT("/Game/Persona/Progression/DA_Banknote.DA_Banknote")); }
APersonaHubObject* Station(UWorld* W)
{ for(TActorIterator<APersonaHubObject> I(W);I;++I) if(I->Definition && I->Definition->Kind==EPersonaHubKind::Casino) return *I;return nullptr; }
int32 CashCount(APersonaCharacter* C)
{ int32 N=0;for(auto P:C->Interaction->Slots) if(P && P->Definition && P->Definition->bBanknote) N+=P->Quantity;return N; }
int32 Blackjack(const TArray<int32>& Cards)
{ int32 Sum=0,Aces=0;for(int32 C:Cards) {int32 R=C%13+2;if(R==14){Sum+=11;++Aces;}else Sum+=FMath::Min(R,10);}while(Sum>21 && Aces-- >0) Sum-=10;return Sum; }
FString CardsText(const TArray<int32>& Cards,int32 Count=99)
{ FString S;const TCHAR* Suits[]={TEXT("♠"),TEXT("♥"),TEXT("♦"),TEXT("♣")};for(int32 I=0;I<FMath::Min(Count,Cards.Num());++I){int32 C=Cards[I],R=C%13+2;FString V=R<11?FString::FromInt(R):R==11?TEXT("J"):R==12?TEXT("Q"):R==13?TEXT("K"):TEXT("A");S+=V+Suits[C/13]+TEXT("  ");}return S; }
int32 GameBit(const FString& G)
{ return G==TEXT("draw") || G==TEXT("holdem") ? 1 : G==TEXT("blackjack")?2:G==TEXT("dice")?4:G==TEXT("russian")?8:G==TEXT("roulette")?16:0; }
}

APersonaProgression::APersonaProgression()
{
    bReplicates=true;bAlwaysRelevant=true;SetReplicateMovement(true);PrimaryActorTick.bCanEverTick=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
    for(int32 I=0;I<3;++I) {auto M=CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Part%d"),I));M->SetupAttachment(RootComponent);M->SetCollisionProfileName(TEXT("BlockAll"));Parts.Add(M);}
}
APersonaProgression* APersonaProgression::Get(UWorld* W)
{ if(W) for(TActorIterator<APersonaProgression> I(W);I;++I) return *I;return nullptr; }
void APersonaProgression::BeginPlay()
{
    Super::BeginPlay();const TCHAR* Names[]={TEXT("vice"),TEXT("top"),TEXT("base")};
    for(int32 I=0;I<3;++I) Parts[I]->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("%sMeshes/SM_WB_%s.SM_WB_%s"),Kit,Names[I],Names[I])));
    if(HasAuthority()) if(auto S=GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();S && S->Active) Restore(S->Active->Progression);
    Refresh();
}
void APersonaProgression::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaProgression,Installed);DOREPLIFETIME(APersonaProgression,Delivered);DOREPLIFETIME(APersonaProgression,CasinoWins);}
void APersonaProgression::Refresh()
{
    auto Ghost=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Persona/Progression/M_BuildPreview.M_BuildPreview"));
    for(int32 I=0;I<Parts.Num();++I){auto M=Parts[I];M->SetVisibility(Installed!=0);M->SetCollisionEnabled(Installed ? ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);M->SetCastShadow((Installed&(1<<I))!=0);for(int32 J=0;J<M->GetNumMaterials();++J)M->SetMaterial(J,(Installed&(1<<I))?M->GetStaticMesh()->GetMaterial(J):Ghost);}
}
FText APersonaProgression::InteractionLabel_Implementation() const
{return FText::FromString(Installed==7?TEXT("E — осмотреть оружие"):TEXT("E / ЛКМ — установить деталь верстака"));}
void APersonaProgression::Interact_Implementation(APersonaCharacter* C)
{if(Installed==7) C->Weapon->Inspect();else Install(C,0);}
bool APersonaProgression::Placement(APersonaCharacter* C,float Yaw,FTransform& At) const
{
    if(!C || !FMath::IsFinite(Yaw))return false;
    FVector Eye;FRotator View;C->GetActorEyesViewPoint(Eye,View);FCollisionQueryParams Q(SCENE_QUERY_STAT(Workbench),false,C);Q.AddIgnoredActor(this);for(auto P:C->Interaction->Slots)if(P)Q.AddIgnoredActor(P);
    FHitResult Hit;if(!GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+View.Vector()*C->Interaction->Reach,ECC_Visibility,Q) || Hit.ImpactNormal.Z<.96 || !Hit.GetActor()->ActorHasTag(TEXT("PersonaBuildFloor")))return false;
    const float Angle=FMath::RoundToFloat(Yaw/15.f)*15;At=FTransform(FRotator(0,Angle,0),Hit.ImpactPoint+FVector(0,0,1.5));
    auto D=APersonaTrialDirector::Get(GetWorld());if(!D || D->Run.Lift!=EPersonaLiftPhase::Hub || (C->GetActorLocation()-D->HubSpawn).Size()>15000)return false;
    if(FVector::DistSquaredXY(Hit.ImpactPoint,D->LiftTop)<FMath::Square(650.f))return false;
    FBox Bounds(ForceInit);for(auto M:Parts)if(M->GetStaticMesh())Bounds+=M->GetStaticMesh()->GetBoundingBox();if(!Bounds.IsValid)return false;
    if(Bounds.ExpandBy(FVector(33,33,90)).IsInside(At.InverseTransformPosition(C->GetActorLocation())))return false;
    // Corners and the centre must all rest on the same horizontal floor.
    for(int32 X:{-1,0,1})for(int32 Y:{-1,0,1}){const FVector P=At.TransformPosition(FVector(X*Bounds.GetExtent().X,Y*Bounds.GetExtent().Y,0));FHitResult F;if(!GetWorld()->LineTraceSingleByChannel(F,P+FVector(0,0,12),P-FVector(0,0,12),ECC_Visibility,Q) || F.ImpactNormal.Z<.96 || FMath::Abs(F.ImpactPoint.Z-Hit.ImpactPoint.Z)>2)return false;}
    FVector Extent=Bounds.GetExtent()+FVector(15,15,0);Extent.Z=FMath::Max(Extent.Z-2.,1.);const FVector Center=At.TransformPosition(Bounds.GetCenter()+FVector(0,0,2));
    return !GetWorld()->OverlapBlockingTestByChannel(Center,At.GetRotation(),ECC_Pawn,FCollisionShape::MakeBox(Extent),Q);
}
void APersonaProgression::Install(APersonaCharacter* C,float Yaw)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit)return;
    auto P=C->Interaction->Held;int32 N=P && P->Definition?P->Definition->AssemblyPart:0;if(N<1 || N>3)return;
    const int32 Bit=1<<(N-1);if(!(Delivered&Bit)){C->Interaction->ClientFeedback(TEXT("Сначала доставьте деталь в хаб"));return;}
    if(Installed&Bit){C->Interaction->ClientFeedback(TEXT("Эта деталь уже установлена"));return;}
    if(Installed){if(C->Interaction->TraceTarget()!=this || FVector::Dist(C->GetActorLocation(),GetActorLocation())>400)return;}
    else {FTransform At;if(!Placement(C,Yaw,At)){C->Interaction->ClientFeedback(TEXT("Нужен свободный ровный пол вдали от лифта"));return;}SetActorTransform(At);}
    Installed|=Bit;C->Interaction->Remove(P);P->Destroy();Refresh();ForceNetUpdate();Save();
}
void APersonaProgression::Capture(FPersonaProgressRecord& Out)
{State.Installed=Installed;State.Delivered=Delivered;State.CasinoWins=CasinoWins;State.Workbench=GetActorTransform();for(TActorIterator<APersonaCasinoTable> I(GetWorld());I;++I){auto R=State.Tables.FindByPredicate([&](const auto& T){return T.Table==I->TableIndex;});FPersonaCasinoTableRecord Snapshot;I->Capture(Snapshot);if(R)*R=Snapshot;else State.Tables.Add(Snapshot);}Out=State;}
void APersonaProgression::Restore(const FPersonaProgressRecord& In)
{State=In;if(!State.CasinoMigrated){if(!State.Round.Done && !State.Round.Owner.IsEmpty()){FPersonaCasinoRefund R;R.Transaction=State.Round.Id;R.Owner=State.Round.Owner;R.Amount=State.Round.Game==TEXT("holdem")?120:10;State.Refunds.Add(R);}State.Round.Done=true;State.Round.ExecutionPending=false;State.CasinoMigrated=true;}Installed=In.Installed;Delivered=In.Delivered;CasinoWins=In.CasinoWins;if(Installed)SetActorTransform(In.Workbench);Refresh();}
void APersonaProgression::Save(){GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();ForceNetUpdate();}
void APersonaProgression::DeliveredCargo()
{
    auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !D)return;
    for(TActorIterator<APersonaProp> I(GetWorld());I;++I)if(I->Definition && I->Definition->AssemblyPart>0){bool OnLift=D->Run.Cargo.ContainsByPredicate([&](const auto& R){return R.Id==I->PersistentItemId;});if(I->Holder)OnLift=D->Run.Passengers.ContainsByPredicate([&](const auto& R){return R.Id==I->Holder->PersistentId;});if(OnLift && FVector::DistSquared((I->Holder?I->Holder->GetActorLocation():I->GetActorLocation()),D->LiftTop)<FMath::Square(600.f))Delivered|=1<<(I->Definition->AssemblyPart-1);}
    Save();
}
FString APersonaProgression::Status() const
{return FString::Printf(TEXT("ВЕРСТАК\nДобыто: %d / 3 · Установлено: %d / 3\nКазино: %d / 5 побед"),FMath::CountBits(uint32(Delivered)),FMath::CountBits(uint32(Installed)),FMath::CountBits(uint32(CasinoWins)));}
void APersonaProgression::Tick(float Delta)
{
    Super::Tick(Delta);if(!HasAuthority())return;MigrateCasinoRefunds();
    if(!State.RewardOwner.IsEmpty() && !(Delivered&2) && !State.RewardItem.IsEmpty()) { bool Exists=false;for(TActorIterator<APersonaProp> I(GetWorld());I;++I)Exists|=I->PersistentItemId==State.RewardItem;if(!Exists) { auto D=APersonaTrialDirector::Get(GetWorld());if(D && !D->Running()){State.RewardOwner.Reset();State.RewardItem.Reset();CasinoWins=0;Save();} } }
    auto& R=State.Round;
    if(R.ExecutionPending) {
        auto S=Station(GetWorld());APersonaCharacter* Victim=nullptr;for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(I->PersistentId==R.Owner)Victim=*I;
        if(S && Victim && !ExecutionGun.IsValid()){const FVector Hand=S->GetActorLocation()+FVector(-12,-160,35);ExecutionGun=GetWorld()->SpawnActor<APersonaDealerGun>(Hand,(Victim->GetActorLocation()-Hand).Rotation());}
        R.ExecutionElapsed+=Delta;if(R.ExecutionElapsed>=1.f){R.ExecutionPending=false;if(Victim && Victim->IsAlive())UGameplayStatics::ApplyDamage(Victim,10000,nullptr,S,UDamageType::StaticClass());Save();}
    }
    if(!R.Done)for(TActorIterator<APersonaCharacter> I(GetWorld());I;++I)if(I->PersistentId==R.Owner && !I->IsAlive()){R.Done=true;R.Escrow=0;R.Message=TEXT("Партия завершена: игрок погиб.");Save();break;}
}
bool APersonaProgression::Pay(APersonaCharacter* C,int32 Amount)
{
    if(Amount<0 || CashCount(C)<Amount)return false;
    const auto Slots=C->Interaction->Slots;for(auto P:Slots)if(P && P->Definition && P->Definition->bBanknote){const int32 Take=FMath::Min(Amount,P->Quantity);P->Quantity-=Take;Amount-=Take;if(!P->Quantity){C->Interaction->Remove(P);P->Destroy();}else P->ForceNetUpdate();if(!Amount)break;}return true;
}
void APersonaProgression::Credit(APersonaCharacter* C,int32 Amount)
{
    while(Amount>0){FPersonaInventoryRecord R;R.Definition=Cash()->GetPathName();R.Quantity=FMath::Min(Amount,Cash()->MaxStack);auto P=UPersonaLoot::Spawn(GetWorld(),R,FTransform(C->GetActorLocation()+C->GetActorForwardVector()*70));if(!P)return;C->Interaction->Store(P);Amount-=R.Quantity;}
}
int32 APersonaProgression::Draw(){auto& R=State.Round;return R.Deck.IsValidIndex(R.Cursor)?R.Deck[R.Cursor++]:0;}
int64 APersonaProgression::PokerValue(const TArray<int32>& Cards)
{
    if(Cards.Num()<5)return 0;int64 Best=0;
    for(int32 A=0;A<Cards.Num()-4;++A)for(int32 B=A+1;B<Cards.Num()-3;++B)for(int32 C=B+1;C<Cards.Num()-2;++C)for(int32 D=C+1;D<Cards.Num()-1;++D)for(int32 E=D+1;E<Cards.Num();++E){int32 V[]={Cards[A],Cards[B],Cards[C],Cards[D],Cards[E]},N[15]={};bool Flush=true;for(int32 I=0;I<5;++I){++N[V[I]%13+2];Flush&=V[I]/13==V[0]/13;}
        int32 Straight=0;for(int32 H=14;H>=5;--H){bool OK=true;for(int32 K=0;K<5;++K)OK&=N[(H-K)==1?14:H-K]>0;if(OK){Straight=H;break;}}
        TArray<int32> Ranks;for(int32 Count=4;Count>=1;--Count)for(int32 Rank=14;Rank>=2;--Rank)if(N[Rank]==Count)Ranks.Add(Rank);
        int32 Cat=0;if(Flush && Straight)Cat=8;else if(N[Ranks[0]]==4)Cat=7;else if(N[Ranks[0]]==3 && N[Ranks[1]]==2)Cat=6;else if(Flush)Cat=5;else if(Straight)Cat=4;else if(N[Ranks[0]]==3)Cat=3;else if(N[Ranks[0]]==2 && N[Ranks[1]]==2)Cat=2;else if(N[Ranks[0]]==2)Cat=1;
        if(Straight && (Cat==4 || Cat==8))Ranks={Straight};int64 Score=Cat;for(int32 I=0;I<5;++I)Score=Score*15+(Ranks.IsValidIndex(I)?Ranks[I]:0);Best=FMath::Max(Best,Score);
    }return Best;
}
void APersonaProgression::Claim(APersonaCharacter* C)
{
    if(State.RewardOwner!=C->PersistentId)return;
    if(!State.RewardItem.IsEmpty())return;
    bool Free=false;for(auto P:C->Interaction->Slots)Free|=!IsValid(P);if(!Free){C->Interaction->ClientFeedback(TEXT("Освободите место для детали"));return;}
    FPersonaInventoryRecord R;R.Definition=Item(2)->GetPathName();auto P=UPersonaLoot::Spawn(GetWorld(),R,C->GetActorTransform());if(P && C->Interaction->Store(P)){State.RewardItem=P->PersistentItemId;}
}
void APersonaProgression::Resolve(APersonaCharacter* C,int32 Outcome,int32 Payout)
{
    auto& R=State.Round;if(R.Done)return;R.Done=true;
    const int32 Amount=Payout>=0?Payout:Outcome>0?20:Outcome==0?10:0;
    Credit(C,Amount+R.Escrow);R.Escrow=0;R.Message+=Outcome>0?TEXT("\nВы победили."):Outcome==0?TEXT("\nНичья. Ставка возвращена."):TEXT("\nВы проиграли.");
    if(Outcome>0){CasinoWins|=GameBit(R.Game);if(CasinoWins==31 && !(Delivered&2) && State.RewardOwner.IsEmpty()){State.RewardOwner=C->PersistentId;Claim(C);}}
    Save();
}
void APersonaProgression::OpenCasino(APersonaCharacter* C)
{
    auto S=Station(GetWorld());auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || !S || !C->Interaction->CanReachLoot(S) || !D || D->Run.Phase!=EPersonaTrialPhase::Casino)return;
    if(!State.Round.Done && State.Round.Owner!=C->PersistentId){C->Interaction->ClientFeedback(TEXT("Дилер занят другим игроком"));return;}Claim(C);SendView(C);
}
void APersonaProgression::SendView(APersonaCharacter* C)
{
    auto& R=State.Round;TArray<FString> Actions;FString T=Status()+FString::Printf(TEXT("\nВаши деньги: %d\n"),CashCount(C));T+=TEXT("Ставка: 10 купюр · Холдем: резерв 120\n");
    if(R.Owner==C->PersistentId){if(R.Done && !R.Id.IsEmpty())T+=TEXT("Последняя партия:\n");T+=R.Message+TEXT("\n");if(!R.Player.IsEmpty())T+=TEXT("Ваши карты: ")+CardsText(R.Player)+TEXT("\n");if(!R.Board.IsEmpty())T+=TEXT("Стол: ")+CardsText(R.Board,R.Done?5:R.Street==0?0:R.Street==1?3:R.Street==2?4:5)+TEXT("\n");if(R.Done && !R.House.IsEmpty())T+=TEXT("Дилер: ")+CardsText(R.House)+TEXT("\n");else if(R.Game==TEXT("blackjack"))T+=TEXT("Дилер: ")+CardsText(R.House,1)+TEXT("?\n");}
    if(R.ExecutionPending){}
    else if(R.Done){Actions={TEXT("start|Покер — пять карт|0"),TEXT("start|Покер — техасский холдем|1"),TEXT("start|Блэкджек|2"),TEXT("start|Кости|3"),TEXT("start|Русская рулетка|4"),TEXT("start|Рулетка|5")};if(State.RewardOwner==C->PersistentId && State.RewardItem.IsEmpty())Actions.Add(TEXT("claim|Забрать деталь верстака|0"));}
    else if(R.Game==TEXT("draw")){for(int32 I=0;I<5;++I)Actions.Add(FString::Printf(TEXT("toggle|Обменять карту %d|%d"),I+1,I));Actions.Add(TEXT("exchange|Обменять выбранные и вскрыться|0"));}
    else if(R.Game==TEXT("holdem")){T+=FString::Printf(TEXT("Банк: %d · Резерв: %d\n"),R.Pot,R.Escrow);Actions={TEXT("call|Чек / уравнять|0"),TEXT("raise|Повысить|0"),TEXT("fold|Пас|0")};}
    else if(R.Game==TEXT("blackjack"))Actions={TEXT("hit|Взять карту|0"),TEXT("stand|Хватит|0")};
    else if(R.Game==TEXT("roulette")){Actions={TEXT("spin|Красное|37"),TEXT("spin|Чёрное|38"),TEXT("spin|Чётное|39"),TEXT("spin|Нечётное|40")};for(int32 I=0;I<=36;++I)Actions.Add(FString::Printf(TEXT("spin|Число %d|%d"),I,I));}
    else Actions={TEXT("next|Продолжить|0")};
    C->Interaction->ClientCasino(R.Id,R.Step,T,Actions);
}
void APersonaProgression::CasinoAction(APersonaCharacter* C,const FString& Id,int32 Step,const FString& Action,int32 Value)
{
    auto S=Station(GetWorld());auto D=APersonaTrialDirector::Get(GetWorld());if(!HasAuthority() || !C || !C->IsAlive() || C->bTransit || !S || !C->Interaction->CanReachLoot(S) || !D || D->Run.Phase!=EPersonaTrialPhase::Casino)return;
    auto& R=State.Round;if(R.ExecutionPending || (!R.Done && R.Owner!=C->PersistentId))return;
    if(Id!=R.Id || Step!=R.Step){SendView(C);return;}
    if(Action==TEXT("claim")){Claim(C);SendView(C);return;}
    if(Action==TEXT("start")){
        if(!R.Done || Value<0 || Value>5)return;const int32 Stake=Value==1?120:10;if(!Pay(C,Stake)){C->Interaction->ClientFeedback(TEXT("Недостаточно купюр для ставки"));SendView(C);return;}
        const TCHAR* Games[]={TEXT("draw"),TEXT("holdem"),TEXT("blackjack"),TEXT("dice"),TEXT("russian"),TEXT("roulette")};R=FPersonaCasinoRound();R.Owner=C->PersistentId;R.Id=FGuid::NewGuid().ToString();R.Game=Games[Value];R.Done=false;R.Escrow=Value==1?115:0;R.Pot=Value==1?15:0;R.Contribution=Value==1?5:0;
        FRandomStream Random(FMath::Rand());for(int32 I=0;I<52;++I)R.Deck.Add(I);for(int32 I=51;I>0;--I)R.Deck.Swap(I,Random.RandRange(0,I));R.Danger=Random.RandRange(0,5);R.Results={Random.RandRange(1,6)+Random.RandRange(1,6),Random.RandRange(1,6)+Random.RandRange(1,6),Random.RandRange(0,36)};
        const int32 N=Value==0?5:Value==1 || Value==2?2:0;for(int32 I=0;I<N;++I){R.Player.Add(Draw());R.House.Add(Draw());}if(Value==1)for(int32 I=0;I<5;++I)R.Board.Add(Draw());R.Message=TEXT("Ставка принята.");
    }else if(!R.Done && R.Owner==C->PersistentId){
        if(R.Game==TEXT("draw") && Action==TEXT("exchange") && Value>=0 && Value<32){for(int32 I=0;I<5;++I)if(Value&(1<<I))R.Player[I]=Draw();TMap<int32,int32> Counts;for(int32 V:R.House)++Counts.FindOrAdd(V%13);for(int32 I=0;I<5;++I)if(Counts[R.House[I]%13]==1 && R.House[I]%13<9)R.House[I]=Draw();const int64 A=PokerValue(R.Player),B=PokerValue(R.House);Resolve(C,A>B?1:A==B?0:-1);}
        else if(R.Game==TEXT("blackjack") && (Action==TEXT("hit") || Action==TEXT("stand"))){if(Action==TEXT("hit"))R.Player.Add(Draw());if(Blackjack(R.Player)>21)Resolve(C,-1);else if(Action==TEXT("stand")){while(Blackjack(R.House)<17)R.House.Add(Draw());const int32 A=Blackjack(R.Player),B=Blackjack(R.House);Resolve(C,B>21 || A>B?1:A==B?0:-1);}}
        else if(R.Game==TEXT("dice") && Action==TEXT("next")){const int32 A=R.Results[0],B=R.Results[1];R.Message=FString::Printf(TEXT("Кости: вы %d, дилер %d"),A,B);Resolve(C,A>B?1:A==B?0:-1);}
        else if(R.Game==TEXT("roulette") && Action==TEXT("spin") && Value>=0 && Value<=40){const int32 N=R.Results[2];const TArray<int32> Reds={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36};const bool Win=Value<=36?N==Value:N>0 && (Value==37?Reds.Contains(N):Value==38?!Reds.Contains(N):Value==39?N%2==0:N%2==1);R.Message=FString::Printf(TEXT("Выпало: %d"),N);Resolve(C,Win?1:-1,Win?(Value<=36?360:20):0);}
        else if(R.Game==TEXT("russian") && Action==TEXT("next")){const int32 Turn=R.Street*2;if(R.Danger==Turn){R.Message=TEXT("Вы проиграли. Дилер достаёт дробовик.");R.ExecutionPending=true;R.ExecutionElapsed=0;ExecutionGun.Reset();Resolve(C,-1);}
            else if(R.Danger==Turn+1){R.Message=TEXT("Дилер проиграл дуэль.");Resolve(C,1);}else{++R.Street;R.Message=TEXT("Оба участника прошли ход. Продолжить дуэль.");}}
        else if(R.Game==TEXT("holdem") && (Action==TEXT("call") || Action==TEXT("raise") || Action==TEXT("fold"))){if(Action==TEXT("fold"))Resolve(C,-1,0);else{const int32 Bet=R.Street<2?10:20;const int32 Cost=Bet*(Action==TEXT("raise")?2:1)-R.Contribution;if(Cost>R.Escrow)return;R.Escrow-=Cost;R.Pot+=Cost+(R.Street==0?FMath::Max(0,Cost-5):Cost);R.Contribution=0;
            TArray<int32> Known=R.House;for(int32 I=0;I<(R.Street==0?0:R.Street==1?3:R.Street==2?4:5);++I)Known.Add(R.Board[I]);const bool HouseFold=Action==TEXT("raise") && Known.Num()>=5 && PokerValue(Known)<759375 && R.House[0]%13<7 && R.House[1]%13<7;
            if(HouseFold)Resolve(C,1,R.Pot);else if(++R.Street==4){auto A=R.Player,B=R.House;A.Append(R.Board);B.Append(R.Board);const int64 AV=PokerValue(A),BV=PokerValue(B);Resolve(C,AV>BV?1:AV==BV?0:-1,AV>BV?R.Pot:AV==BV?R.Pot/2:0);}}}
        else return;
    }else return;
    ++R.Step;Save();SendView(C);
}

void UPersonaInteraction::ServerCasino_Implementation(const FString& Id,int32 Step,const FString& Action,int32 Value)
{
    auto C=Cast<APersonaCharacter>(GetOwner());
    if(Id.StartsWith(TEXT("vehicle:"))){if(auto V=APersonaHeistVehicle::Find(GetWorld(),Id.Mid(8)))V->PanelAction(C,Step,Action,Value);return;}
    if(Id==TEXT("cashier")){if(Action!=TEXT("buy") && Action!=TEXT("sell"))return;for(TActorIterator<APersonaCasinoCashier>I(GetWorld());I;++I)if(C && CanReachLoot(*I)){I->Exchange(C,Step,Value,Action==TEXT("buy"));break;}return;}
    if(Id.StartsWith(TEXT("table:"))){if(auto T=APersonaCasinoTable::Get(GetWorld(),FCString::Atoi(*Id.Mid(6)))){if(Action==TEXT("sit"))T->Sit(C,Value);else T->Action(C,T->RoundId,Step,FName(*Action),Value);}return;}
}
void UPersonaInteraction::ClientCasino_Implementation(const FString& Id,int32 Step,const FString& Text,const TArray<FString>& Actions)
{
    auto PC=Cast<APlayerController>(Cast<APersonaCharacter>(GetOwner())->Controller);if(!PC)return;
    if(Id.StartsWith(TEXT("lockupdate:"))){if(CasinoPanel && CasinoPanel->RoundId==TEXT("vehicle:")+Id.Mid(11))CasinoPanel->Update(CasinoPanel->RoundId,Step,Text,Actions);return;}
    if(Actions.IsEmpty()) { if(CasinoPanel)CasinoPanel->Close();if(!Text.IsEmpty())ClientFeedback(Text);return; }
    const bool ExistingPhysical=CasinoPanel && (CasinoPanel->TableMode || CasinoPanel->CashierMode) && CasinoPanel->IsInViewport() && CasinoPanel->GetVisibility()!=ESlateVisibility::Collapsed;
    if(!CasinoPanel){if(auto PersonaPC=Cast<APersonaPlayerController>(PC))PersonaPC->CloseOverlays();CasinoPanel=CreateWidget<UPersonaCasinoPanel>(PC);}CasinoPanel->Update(Id,Step,Text,Actions);if(!CasinoPanel->IsInViewport())CasinoPanel->AddToViewport(90);
    if(CasinoPanel->TableMode)if(auto PersonaPC=Cast<APersonaPlayerController>(PC);PersonaPC && PersonaPC->IsPauseOpen()){CasinoPanel->SetVisibility(ESlateVisibility::Collapsed);return;}
    if(ExistingPhysical)return;
    PC->SetIgnoreLookInput(true);PC->SetIgnoreMoveInput(true);PC->bShowMouseCursor=true;FInputModeGameAndUI Mode;Mode.SetWidgetToFocus(CasinoPanel->TakeWidget());Mode.SetHideCursorDuringCapture(false);PC->SetInputMode(Mode);
}
void UPersonaCasinoButton::Setup(UPersonaCasinoPanel* InPanel,const FString& Label,const FString& InAction,int32 InValue)
{
    Panel=InPanel;Action=InAction;Value=InValue;
    auto Wrap=WidgetTree->ConstructWidget<UBorder>();Wrap->SetBrushColor(FLinearColor::Transparent);Wrap->SetPadding(FMargin(3));
    Control=WidgetTree->ConstructWidget<UButton>();Caption=WidgetTree->ConstructWidget<UTextBlock>();Caption->SetText(FText::FromString(Label));Caption->SetFont(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"),16));Control->SetContent(Caption);Control->SetBackgroundColor(FLinearColor(.16f,.17f,.18f,1));Cast<UButtonSlot>(Caption->Slot)->SetPadding(FMargin(12,7));Control->OnClicked.AddDynamic(this,&ThisClass::Click);Wrap->SetContent(Control);WidgetTree->RootWidget=Wrap;
}
void UPersonaCasinoButton::State(const FString& Label,bool Enabled,const FString& Reason)
{if(Caption)Caption->SetText(FText::FromString(Label));if(Control)Control->SetIsEnabled(Enabled);if(WidgetTree && WidgetTree->RootWidget)WidgetTree->RootWidget->SetToolTipText(FText::FromString(Reason));}
void UPersonaCasinoButton::Click(){if(Panel)Panel->Action(Action,Value);}
void UPersonaCasinoPanel::Update(const FString& Id,int32 InStep,const FString& Text,const TArray<FString>& Actions)
{
    if(Text.StartsWith(TEXT("cashier014|"))){RoundId=Id;Step=InStep;UpdateCashier(Text.Mid(11));return;}
    if(Text.StartsWith(TEXT("table014|"))){RoundId=Id;Step=InStep;UpdateTable(Text.Mid(9),Actions);return;}
    SetIsFocusable(true);LockMode=Id.StartsWith(TEXT("vehicle:")) && Text.StartsWith(TEXT("lock|"));if(LockMode){TArray<FString> V;Text.ParseIntoArray(V,TEXT("|"));if(V.Num()==5){LockPhase=FCString::Atoi(*V[1]);PlugTurn=FCString::Atof(*V[2]);LockStrain=FCString::Atof(*V[3]);LockClock=FCString::Atof(*V[4]);}RoundId=Id;Step=InStep;if(List)List->SetVisibility(ESlateVisibility::Collapsed);return;}if(List)List->SetVisibility(ESlateVisibility::Visible);if(RoundId!=Id)ExchangeMask=0;RoundId=Id;Step=InStep;
    if(!List) { auto Border=WidgetTree->ConstructWidget<UBorder>();Border->SetBrushColor(FLinearColor(.012f,.015f,.018f,.98f));Border->SetPadding(FMargin(140,30));auto Scroll=WidgetTree->ConstructWidget<UScrollBox>();Border->SetContent(Scroll);List=WidgetTree->ConstructWidget<UVerticalBox>();Scroll->AddChild(List);auto Canvas=WidgetTree->ConstructWidget<UCanvasPanel>();WidgetTree->RootWidget=Canvas;auto Size=WidgetTree->ConstructWidget<USizeBox>();Size->SetWidthOverride(520);Size->SetMaxDesiredHeight(560);Size->SetContent(Border);auto PanelSlot=Canvas->AddChildToCanvas(Size);PanelSlot->SetAnchors(FAnchors(.5,.5));PanelSlot->SetAlignment(FVector2D(.5,.5));PanelSlot->SetAutoSize(true);Border->SetPadding(FMargin(24)); } List->ClearChildren();
    auto T=WidgetTree->ConstructWidget<UTextBlock>();T->SetText(FText::FromString(Text));T->SetAutoWrapText(true);List->AddChild(T);
    for(const auto& A:Actions){TArray<FString> P;A.ParseIntoArray(P,TEXT("|"));if(P.Num()!=3)continue;auto B=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());B->Setup(this,P[1],P[0],FCString::Atoi(*P[2]));List->AddChild(B);}auto CloseButton=CreateWidget<UPersonaCasinoButton>(GetOwningPlayer());CloseButton->Setup(this,TEXT("Закрыть · Esc"),TEXT("close"));List->AddChild(CloseButton);
}
void UPersonaCasinoPanel::Action(const FString& Value,int32 Param)
{
    if(TableMode || CashierMode){SessionAction(Value,Param);return;}
    if(Value==TEXT("close")){Close();return;}if(Value==TEXT("toggle")){ExchangeMask^=1<<Param;auto T=Cast<UTextBlock>(List->GetChildAt(0));if(T){FString S=T->GetText().ToString();int32 At=S.Find(TEXT("\nОбмен:"));if(At!=INDEX_NONE)S.LeftInline(At);S+=TEXT("\nОбмен:");for(int32 I=0;I<5;++I)if(ExchangeMask&(1<<I))S+=FString::Printf(TEXT(" %d"),I+1);T->SetText(FText::FromString(S));}return;}
    if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))C->Interaction->ServerCasino(RoundId,Step,Value,Value==TEXT("exchange")?ExchangeMask:Param);
    if(RoundId.StartsWith(TEXT("table:")))Close();
}
void UPersonaCasinoPanel::Close()
{SetPeek(false);ClearInspection();SetTableLook(false);CancelTableDrag();TableLook=false;if(FSlateApplication::IsInitialized())FSlateApplication::Get().ReleaseAllPointerCapture();if(PhysicalCashier)if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))C->Interaction->ServerCashierRelease(PhysicalCashier);auto PC=GetOwningPlayer();RemoveFromParent();if(auto C=Cast<APersonaCharacter>(PC->GetPawn())){if(LockMode)C->Interaction->ServerCasino(RoundId,Step,TEXT("release_lock"),0);C->Interaction->CasinoPanel=nullptr;}PC->ResetIgnoreLookInput();PC->ResetIgnoreMoveInput();PC->bShowMouseCursor=false;PC->SetInputMode(FInputModeGameOnly());}
FReply UPersonaCasinoPanel::NativeOnKeyDown(const FGeometry& G,const FKeyEvent& E)
{
    if(TableMode || CashierMode)
    {
        if(E.GetKey()==EKeys::Escape){if(!SessionBack()){if(CashierMode)Close();else if(auto PC=Cast<APersonaPlayerController>(GetOwningPlayer()))PC->TogglePauseMenu();}return FReply::Handled();}
        if(E.GetKey()==EKeys::E){if(!E.IsRepeat())SessionAction(TEXT("leave"));return FReply::Handled();}
        if(E.GetKey()==EKeys::Tab || E.GetKey()==EKeys::SpaceBar)return FReply::Handled();
        return Super::NativeOnKeyDown(G,E);
    }
    if(LockMode && LockPhase==1 && E.GetKey()==EKeys::SpaceBar){if(!E.IsRepeat())if(auto C=Cast<APersonaCharacter>(GetOwningPlayerPawn()))C->Interaction->ServerCasino(RoundId,Step,TEXT("contact"),0);return FReply::Handled();}
    if(E.GetKey()==EKeys::Escape || E.GetKey()==EKeys::Tab){Close();return FReply::Handled();}return Super::NativeOnKeyDown(G,E);
}

APersonaDealerGun::APersonaDealerGun()
{ bReplicates=true;SetReplicateMovement(false);PrimaryActorTick.bCanEverTick=true;Mesh=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Gun"));SetRootComponent(Mesh);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
void APersonaDealerGun::BeginPlay()
{ Super::BeginPlay();if(HasAuthority())Hand=GetActorLocation();if(auto Def=LoadObject<UPersonaItemDefinition>(nullptr,TEXT("/Game/Persona/Items/DA_Shotgun.DA_Shotgun")))Mesh->SetStaticMesh(Def->Mesh);SetLifeSpan(4.f); }
void APersonaDealerGun::Tick(float Delta)
{ Super::Tick(Delta);if(FireAt<=0 || !GetWorld()->GetGameState())return;const float Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();Age=2.5f-(FireAt-Now);SetActorLocation(Hand-FVector(0,0,55*(1-FMath::Clamp(Age/.8f,0.f,1.f))));if(Now>=FireAt && !Fired){Fired=true;UGameplayStatics::PlaySoundAtLocation(this,LoadObject<USoundBase>(nullptr,TEXT("/Game/Persona/Audio/ShotgunFire1.ShotgunFire1")),Hand);APersonaFX::Play(GetWorld(),TEXT("Muzzle"),Hand+GetActorForwardVector()*45,GetActorRotation());} }

void APersonaProgression::RecordTableVictory(APersonaCharacter* C,FName Game)
{
    if(!HasAuthority() || !C)return;const int32 Bit=GameBit(Game.ToString());const bool New=Bit && !(CasinoWins&Bit);CasinoWins|=Bit;
    if(New && CasinoWins==31 && !(Delivered&2) && State.RewardOwner.IsEmpty())State.RewardOwner=C->PersistentId;
    Claim(C);
}
void APersonaProgression::MigrateCasinoRefunds()
{
    if(GetWorld()->GetTimeSeconds()<2)return;bool Changed=false;for(auto& R:State.Refunds)if(R.Amount>0)for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->PersistentId==R.Owner && I->IsAlive() && !I->bOffline){const int32 Paid=APersonaCasinoTable::Credit(*I,R.Amount,false);R.Amount-=Paid;Changed|=Paid>0;break;}if(Changed)Save();
}

void APersonaDealerGun::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaDealerGun,FireAt);DOREPLIFETIME(APersonaDealerGun,Hand);}
