#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "PersonaSave.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
int32 CashierCount(APersonaCharacter* C,bool Chips){int32 N=0;if(C)for(auto P:C->Interaction->Slots)if(P && P->Definition && (Chips?P->Definition->bCasinoChip:P->Definition->bBanknote))N+=P->Quantity;return N;}
UPersonaItemDefinition* CashierCurrency(bool Chips){return LoadObject<UPersonaItemDefinition>(nullptr,Chips?TEXT("/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip"):TEXT("/Game/Persona/Progression/DA_Banknote.DA_Banknote"));}
void StoreCashierLedger(AActor* Cashier,const TMap<FString,int64>& Requests,const TMap<FString,int32>& Revisions)
{if(auto P=APersonaProgression::Get(Cashier->GetWorld())){P->State.CashierRequests=Requests;P->State.CashierRevisions=Revisions;}Cashier->GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>()->SaveWorld();}
}
APersonaCasinoCashier::APersonaCasinoCashier()
{
    bReplicates=true;bAlwaysRelevant=true;PrimaryActorTick.bCanEverTick=true;SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("CashierWindow")));
    Mesh=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WindowInteraction"));Mesh->SetupAttachment(GetRootComponent());Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Mesh->SetRelativeScale3D(FVector(.8,.85,1.3));Mesh->SetVisibility(false);Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);Mesh->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Mesh->SetCanEverAffectNavigation(false);
    Clerk=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Clerk"));Clerk->SetupAttachment(GetRootComponent());Clerk->SetCollisionEnabled(ECollisionEnabled::NoCollision);Clerk->SetRelativeRotation(FRotator(0,-90,0));Clerk->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
}
void APersonaCasinoCashier::BeginPlay(){Super::BeginPlay();Clerk->SetRelativeLocation(ClerkOffset);Clerk->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Persona/Characters/SK_Persona.SK_Persona")));if(auto A=APersonaCasinoTable::Assets())Clerk->PlayAnimation(A->Animations.FindRef(TEXT("CashierIdle")),true);}
void APersonaCasinoCashier::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(APersonaCasinoCashier,ExchangeAnimationEnd);DOREPLIFETIME(APersonaCasinoCashier,Customer);}
FText APersonaCasinoCashier::InteractionLabel_Implementation()const{return FText::FromString(Customer.IsEmpty()?TEXT("Обмен"):TEXT("Касса занята"));}
void APersonaCasinoCashier::Interact_Implementation(APersonaCharacter* C)
{
    if(!HasAuthority() || !C || !C->IsAlive() || C->Vehicle || C->CasinoTable || !C->Interaction->CanReachLoot(this))return;
    if(!Customer.IsEmpty() && Customer!=C->PersistentId){C->Interaction->ClientFeedback(TEXT("Касса занята"));return;}
    if(auto P=APersonaProgression::Get(GetWorld())){for(const auto& Entry:P->State.CashierRequests)Requests.FindOrAdd(Entry.Key)=FMath::Max(Requests.FindRef(Entry.Key),Entry.Value);for(const auto& Entry:P->State.CashierRevisions)Revisions.FindOrAdd(Entry.Key)=FMath::Max(Revisions.FindRef(Entry.Key),Entry.Value);}
    C->Interaction->CancelActions();Customer=C->PersistentId;C->CasinoCashier=this;C->OnRep_Cashier();C->ForceNetUpdate();C->CasinoGripSequence=Requests.FindRef(Customer);++Revisions.FindOrAdd(Customer);for(TActorIterator<APersonaCasinoTable>I(GetWorld());I;++I)I->Collect(C);StoreCashierLedger(this,Requests,Revisions);SyncTender(C);SendView(C);ForceNetUpdate();
}
void APersonaCasinoCashier::SyncTender(APersonaCharacter* C)
{
    if(!HasAuthority() || !C || C->PersistentId!=Customer)return;
    for(auto Item:C->Interaction->Slots)if(Item && !Item->bStowed){Item->bStowed=true;Item->OnRep_Holder();Item->ForceNetUpdate();}
    const FName Kinds[]={TEXT("CashBills"),TEXT("CashChips"),TEXT("CashTray")};
    for(int32 I=0;I<3;++I)
    {
        auto Found=Tender.FindByPredicate([&](auto P){return IsValid(P) && P->PieceRole==Kinds[I];});APersonaCasinoPiece* P=Found?Found->Get():nullptr;
        if(!P){FActorSpawnParameters S;S.OverrideLevel=GetLevel();P=GetWorld()->SpawnActor<APersonaCasinoPiece>(GetActorLocation(),GetActorRotation(),S);if(!P)continue;P->Cashier=this;P->PieceRole=Kinds[I];P->OwnerId=Customer;P->AttachToComponent(GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);Tender.Add(P);}
        P->SetActorRelativeLocation(CounterOffset+(I==0?FVector(8,-25,0):I==1?FVector(8,25,0):FVector::ZeroVector));P->SetActorRelativeRotation(FRotator::ZeroRotator);P->Amount=I==0?CashierCount(C,false):I==1?CashierCount(C,true):0;P->ForceNetUpdate();
    }
}
void APersonaCasinoCashier::SendView(APersonaCharacter* C,const FString& Feedback)
{
    if(!C || C->PersistentId!=Customer)return;auto D=MakeShared<FJsonObject>();D->SetStringField(TEXT("actor"),GetName());D->SetStringField(TEXT("request"),LexToString(Requests.FindRef(Customer)));D->SetStringField(TEXT("feedback"),Feedback);D->SetStringField(TEXT("hand"),FString());D->SetNumberField(TEXT("call"),0);D->SetNumberField(TEXT("bills"),CashierCount(C,false));D->SetNumberField(TEXT("chips"),CashierCount(C,true));D->SetBoolField(TEXT("empty"),CashierCount(C,false)==0 && CashierCount(C,true)==0);
    FString Text;FJsonSerializer::Serialize(D,TJsonWriterFactory<>::Create(&Text));C->Interaction->ClientCasino(TEXT("cashier"),Revisions.FindRef(Customer),TEXT("cashier014|")+Text,{TEXT("physical")});
}
void APersonaCasinoCashier::Release(APersonaCharacter* C)
{
    if(!HasAuthority() || !C || Customer!=C->PersistentId)return;C->CasinoGripPiece=nullptr;C->CasinoCashier=nullptr;C->OnRep_Cashier();C->ForceNetUpdate();for(auto P:Tender)if(IsValid(P))P->Destroy();Tender.Reset();Customer.Reset();C->Interaction->RefreshEquipped();ForceNetUpdate();
}
void APersonaCasinoCashier::Grip(APersonaCharacter* C,APersonaCasinoPiece* P,FVector Point,int32 Amount,int64 Epoch)
{
    if(!HasAuthority() || !C || C->PersistentId!=Customer || !C->IsAlive() || !C->Interaction->CanReachLoot(this) || Epoch<=Requests.FindRef(Customer) || Epoch<C->CasinoGripSequence)return;
    if(!P){C->CasinoGripPiece=nullptr;C->ForceNetUpdate();return;}
    if(P->Cashier!=this || P->OwnerId!=Customer || (P->PieceRole!=TEXT("CashBills") && P->PieceRole!=TEXT("CashChips")) || Point.ContainsNaN() || FVector::Dist(Point,C->GetMesh()->GetSocketLocation(TEXT("upperarm_r")))>85 || Point.Z<GetActorLocation().Z+CounterOffset.Z+1)return;
    C->CasinoGripSequence=Epoch;C->CasinoGripPiece=P;C->CasinoGripTarget=Point;C->CasinoGripAmount=FMath::Clamp(Amount,0,P->Amount);C->ForceNetUpdate();
}
void APersonaCasinoCashier::Drop(APersonaCharacter* C,int32 Revision,int64 RequestId,FName TenderKind,int32 Amount,FVector Point)
{
    if(!HasAuthority() || !C || C->PersistentId!=Customer || !C->IsAlive() || !C->Interaction->CanReachLoot(this))return;
    if(RequestId<=Requests.FindRef(Customer)){SendView(C);return;}Requests.Add(Customer,RequestId);if(C->CasinoGripSequence==RequestId){C->CasinoGripPiece=nullptr;C->ForceNetUpdate();}
    if(TenderKind==TEXT("cancel")){SendView(C);return;}
    if(Revision!=Revisions.FindRef(Customer) || Point.ContainsNaN() || !(FVector::Dist2D(Point,CounterOffset)<17 && FMath::Abs(Point.Z-CounterOffset.Z)<4 || FVector::Dist(Point,ClerkOffset+FVector(0,0,125))<40) || (TenderKind!=TEXT("CashBills") && TenderKind!=TEXT("CashChips"))){SendView(C,TEXT("Передайте на поднос кассиру"));return;}
    Exchange(C,Revision,Amount,TenderKind==TEXT("CashBills"));
}
void APersonaCasinoCashier::Exchange(APersonaCharacter* C,int32 Revision,int32 Amount,bool Buy)
{
    if(!HasAuthority() || !C || Customer!=C->PersistentId || !C->IsAlive() || !C->Interaction->CanReachLoot(this) || Revisions.FindRef(Customer)!=Revision)return;
    if(!Buy && Amount==0)Amount=CashierCount(C,true);auto Target=CashierCurrency(Buy);
    if(!Target || Amount<1 || Amount>9999 || CashierCount(C,!Buy)<Amount){SendView(C,TEXT("Недостаточно купюр или фишек"));return;}
    int32 Space=0,Remaining=Amount;for(auto P:C->Interaction->Slots)
    {if(!P)Space+=Target->MaxStack;else if(P->Definition==Target)Space+=Target->MaxStack-P->Quantity;else if(P->Definition && (Buy?P->Definition->bBanknote:P->Definition->bCasinoChip)){const int32 Take=FMath::Min(Remaining,P->Quantity);Remaining-=Take;if(Take==P->Quantity)Space+=Target->MaxStack;}}
    if(Space<Amount){StoreCashierLedger(this,Requests,Revisions);SendView(C,TEXT("Нет места в инвентаре. Обмен не выполнен."));return;}
    ++Revisions.FindOrAdd(Customer);
    if(APersonaCasinoTable::Debit(C,Amount,!Buy)){ExchangeAnimationEnd=GetWorld()->GetGameState()->GetServerWorldTimeSeconds()+1.4f;ForceNetUpdate();const int32 Added=APersonaCasinoTable::Credit(C,Amount,Buy);check(Added==Amount);StoreCashierLedger(this,Requests,Revisions);}
    SyncTender(C);SendView(C);
}
void APersonaCasinoCashier::Tick(float Delta)
{
    Super::Tick(Delta);const float Time=GetWorld()->GetGameState()?GetWorld()->GetGameState()->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();const bool Exchanging=Time<ExchangeAnimationEnd;
    if(Exchanging!=ClerkExchanging){ClerkExchanging=Exchanging;if(auto A=APersonaCasinoTable::Assets())Clerk->PlayAnimation(A->Animations.FindRef(Exchanging?TEXT("CashierExchange"):TEXT("CashierIdle")),!Exchanging);}
    if(HasAuthority() && !Customer.IsEmpty())
    {
        APersonaCharacter* C=nullptr;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->PersistentId==Customer){C=*I;break;}
        if(!C || !C->IsAlive() || C->bOffline || FVector::DistSquared(C->GetActorLocation(),GetActorLocation())>FMath::Square(300.f)){if(C){Release(C);C->Interaction->ClientCasino(TEXT("cashier"),0,FString(),{});}else{for(auto P:Tender)if(IsValid(P))P->Destroy();Tender.Reset();Customer.Reset();ForceNetUpdate();}}
        else SyncTender(C);
    }
}
void UPersonaInteraction::ServerCashierDrop_Implementation(APersonaCasinoCashier* Cashier,int32 Revision,int64 Request,FName TenderKind,int32 Amount,FVector_NetQuantize Point){if(Cashier)Cashier->Drop(Cast<APersonaCharacter>(GetOwner()),Revision,Request,TenderKind,Amount,Point);}
void UPersonaInteraction::ServerCashierGrip_Implementation(APersonaCasinoCashier* Cashier,APersonaCasinoPiece* Piece,FVector_NetQuantize Point,int32 Amount,int64 Epoch){if(Cashier)Cashier->Grip(Cast<APersonaCharacter>(GetOwner()),Piece,Point,Amount,Epoch);}
void UPersonaInteraction::ServerCashierRelease_Implementation(APersonaCasinoCashier* Cashier){if(Cashier)Cashier->Release(Cast<APersonaCharacter>(GetOwner()));}
