#include "PersonaInteraction.h"
#include "PersonaHeists.h"
#include "PersonaProgression.h"
#include "PersonaBattle.h"
#include "PersonaBattleArena.h"
#include "PersonaCharacter.h"
#include "PersonaFramework.h"
#include "PersonaLoot.h"
#include "PersonaWeapon.h"
#include "PersonaHub.h"
#include "PersonaAttributes.h"
#include "AbilitySystemComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "Perception/AISense_Hearing.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
bool VisibleLootPoint(UWorld* World,const FVector& Eye,const FVector& Point,AActor* Target,const FCollisionQueryParams& Query)
{
    FHitResult Blocker;
    return !World->LineTraceSingleByChannel(Blocker,Eye,Point+(Point-Eye).GetSafeNormal()*2.f,ECC_Visibility,Query) || Blocker.GetActor()==Target;
}
}

UPersonaInteraction::UPersonaInteraction() { SetIsReplicatedByDefault(true); Slots.SetNum(PersonaInventory::SlotCount); PrimaryComponentTick.bCanEverTick=true; }
void UPersonaInteraction::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(UPersonaInteraction, bCarryingFlag); DOREPLIFETIME(UPersonaInteraction, Held); DOREPLIFETIME(UPersonaInteraction, Slots); DOREPLIFETIME(UPersonaInteraction, SelectedSlot);
}
FHitResult UPersonaInteraction::TraceHit() const
{
    FHitResult Hit;
    auto C=Cast<APersonaCharacter>(GetOwner()); if(!C) return Hit;
    FVector Start; FRotator Rotation; C->GetActorEyesViewPoint(Start,Rotation);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(PersonaInteraction),false,C);
    for(auto Item:Slots) if(Item) Query.AddIgnoredActor(Item);
    if(bCarryingFlag) for(TActorIterator<APersonaForestFlag> It(GetWorld()); It; ++It) Query.AddIgnoredActor(*It);
    GetWorld()->LineTraceSingleByChannel(Hit,Start,Start+Rotation.Vector()*Reach,ECC_Visibility,Query);
    // Living characters normally ignore the interaction channel. Employees
    // need a precise visible capsule target on both server and client.
    for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)
        if(It->IsAlive() && It->PersistentId.Contains(TEXT("_heist_Employee")))
        {
            FHitResult Candidate;
            if(It->GetCapsuleComponent()->SweepComponent(Candidate,Start,Start+Rotation.Vector()*Reach,FQuat::Identity,FCollisionShape::MakeSphere(5)) &&
                Candidate.Distance<=(Hit.bBlockingHit?Hit.Distance:Reach) && VisibleLootPoint(GetWorld(),Start,Candidate.ImpactPoint,*It,Query))Hit=Candidate;
        }
    // Precise interaction still wins for doors, items and directly aimed bodies.
    if(Hit.GetActor() && Hit.GetActor()->Implements<UPersonaInteractable>()) return Hit;
    float BestDistance=TNumericLimits<float>::Max();
    const FVector End=Start+Rotation.Vector()*CorpseLootReach;
    for(TActorIterator<APersonaCharacter> It(GetWorld());It;++It)
    {
        if((!It->bNPC && !It->bDryCollapse && !GetWorld()->GetMapName().Contains(TEXT("L_SectorBattle"))) || !It->bDead || It->bSpectator) continue;
        auto Body=It->GetMesh();
        if(Body->Bounds.GetBox().ComputeSquaredDistanceToPoint(Start)>FMath::Square(CorpseLootReach)) continue;
        // Sweep only the actual ragdoll mesh. A world sweep would stop on the
        // floor before reaching a prone body near the edge of the crosshair.
        FHitResult Candidate;
        if(!Body->SweepComponent(Candidate,Start,End,FQuat::Identity,FCollisionShape::MakeSphere(CorpseLootRadius))) continue;
        if(Candidate.Distance>=BestDistance || FVector::DistSquared(Start,Candidate.ImpactPoint)>FMath::Square(CorpseLootReach)) continue;
        if(!VisibleLootPoint(GetWorld(),Start,Candidate.ImpactPoint,*It,Query)) continue;
        Hit=Candidate; BestDistance=Candidate.Distance;
    }
    return Hit;
}
AActor* UPersonaInteraction::TraceTarget() const { return TraceHit().GetActor(); }
void UPersonaInteraction::TryInteract()
{
    if(LootTarget) { CloseLoot(); return; }
    if(auto C=Cast<APersonaCharacter>(GetOwner());C && C->Vehicle && TraceTarget()!=C->Vehicle){C->ServerVehicleAction(TEXT("exit"));return;}
    if(auto P=APersonaProgression::Get(GetWorld()); P && P->Installed && TraceTarget()==P && TryBuild()) return;
    const auto Hit=TraceHit(); auto Hub=Cast<APersonaHubObject>(Hit.GetActor());
    ServerInteract(Hit.GetActor(),Hub ? Hub->HitPart(Hit.GetComponent()) : NAME_None);
}
void UPersonaInteraction::ServerInteract_Implementation(AActor* Target,FName Part)
{
    auto C=Cast<APersonaCharacter>(GetOwner()); const auto Hit=TraceHit();
    if(C && C->IsAlive() && !C->bTransit)
    {
        // Aimed loot still wins; otherwise E anywhere on the platform operates it.
        const auto H=Cast<APersonaHubObject>(Target);
        if(!Target || (H && H->Definition && H->Definition->Kind==EPersonaHubKind::Lift))
            if(C->GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>()->UseLift(C)) return;
    }
    if(!C || !C->IsAlive() || C->bTransit || !IsValid(Target) || Target!=Hit.GetActor() || !Target->Implements<UPersonaInteractable>()) return;
    if(auto Hub=Cast<APersonaHubObject>(Target); Hub && Hub->HasCompartments())
    {
        if(Part!=Hub->HitPart(Hit.GetComponent())) return;
        if(!Part.IsNone()) { Hub->InteractPart(C,Part); return; }
        if(Hub->Definition->Kind==EPersonaHubKind::Storage) return;
    }
    IPersonaInteractable::Execute_Interact(Target,C);
}
void UPersonaInteraction::ServerRelease_Implementation(bool Throw)
{
    auto C = Cast<APersonaCharacter>(GetOwner());
    if (!C || !C->IsAlive() || C->bTransit || C->Vehicle || C->CasinoTable || C->CasinoCashier) return;
    if (bCarryingFlag) { if(auto D=APersonaTrialDirector::Get(GetWorld())) D->LeaveFlag(C); }
    else ReleaseHeld(Throw);
}
void UPersonaInteraction::ReleaseHeld(bool Throw) { if (GetOwner()->HasAuthority() && Held) Held->Release(Throw); }
void UPersonaInteraction::ReleaseAll() { const auto Items = Slots; for (auto Item : Items) if (Item) Item->Release(false); }
void UPersonaInteraction::ClientFeedback_Implementation(const FString& Message) { Feedback = Message; FeedbackUntil = GetWorld()->GetTimeSeconds()+2.5; }
void UPersonaInteraction::ServerSelectSlot_Implementation(int32 Slot)
{
    auto C = Cast<APersonaCharacter>(GetOwner());
    if (!C || !C->IsAlive() || C->Vehicle || C->CasinoTable || C->CasinoCashier || bCarryingFlag || !Slots.IsValidIndex(Slot)) return;
    ServerChargeStart=-1; ServerChargedItem.Reset(); C->Weapon->Cancel(); SelectedSlot = Slot; RefreshEquipped();
}
void UPersonaInteraction::RefreshEquipped()
{
    Held = !bCarryingFlag && Slots.IsValidIndex(SelectedSlot) ? Slots[SelectedSlot] : nullptr;
    for (auto Item : Slots) if (Item) { auto C=Cast<APersonaCharacter>(GetOwner());Item->bStowed = Item != Held || (C && (C->CasinoTable || C->CasinoCashier)); Item->OnRep_Holder(); Item->ForceNetUpdate(); }
    GetOwner()->ForceNetUpdate();
}
void UPersonaInteraction::Remove(APersonaProp* Item)
{
    for (auto& Slot : Slots) if (Slot == Item) Slot = nullptr;
    if (Held == Item) Held = nullptr;
    GetOwner()->ForceNetUpdate();
}
bool UPersonaInteraction::Store(APersonaProp* Item)
{
    auto C = Cast<APersonaCharacter>(GetOwner());
    if (!C || !C->HasAuthority() || !C->IsAlive() || !IsValid(Item) || Item->Quantity <= 0) return false;
    if (Item->Holder && !Item->Holder->bOffline) return false;
    // Merge only identical definitions. No client-provided counts or stack limits.
    for (auto Slot : Slots)
        if (Slot && Item->Definition && Slot->Definition == Item->Definition && Slot->Quantity < Slot->StackLimit())
        {
            const int32 Count = FMath::Min(Item->Quantity, Slot->StackLimit()-Slot->Quantity);
            Slot->Quantity += Count; Item->Quantity -= Count; Slot->ForceNetUpdate(); Item->ForceNetUpdate();
            if (!Item->Quantity) { if (Item->Holder) Item->Holder->Interaction->Remove(Item); Item->Destroy(); return true; }
        }
    const int32 Empty = Slots.IndexOfByPredicate([](const auto& Slot) { return !IsValid(Slot); });
    if (Empty == INDEX_NONE) { ClientFeedback(TEXT("Хотбар заполнен")); return false; }
    if (Item->Holder) Item->Holder->Interaction->Remove(Item);
    Item->Holder = C; Item->SetOwner(C); Slots[Empty] = Item;
    if (!Held) SelectedSlot = Empty;
    RefreshEquipped(); return true;
}
APersonaProp::APersonaProp()
{
    bReplicates = true; SetReplicateMovement(true); SetNetUpdateFrequency(30);
    // Carried loot shares its pawn's relevance and priority. Otherwise a new
    // inventory actor can wait behind the arena's many replicated corpses.
    // Loose props have no owner and retain normal distance-based relevance.
    bNetUseOwnerRelevancy=true;
    PrimaryActorTick.bCanEverTick = true;
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); SetRootComponent(Mesh);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube"));
    Mesh->SetStaticMesh(Cube.Object); Mesh->SetWorldScale3D(FVector(0.35f));
    Mesh->SetSimulatePhysics(true); Mesh->SetCollisionProfileName(TEXT("PersonaInteractable"));
    Mesh->SetUseCCD(true);
    Mesh->SetCollisionResponseToChannel(ECC_GameTraceChannel2,ECR_Ignore);
    // Actor movement replicates the rigid body; the replicated item definition
    // owns mesh selection. Replicating StaticMesh as well races its rep-notify
    // against OnRep_Item and can leave an inconsistent component on clients.
    Mesh->SetIsReplicated(false); Mesh->SetRenderCustomDepth(true); Mesh->SetCustomDepthStencilValue(2);
    OwnerViewMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("OwnerViewMesh"));
    OwnerViewMesh->SetupAttachment(Mesh); OwnerViewMesh->SetStaticMesh(Cube.Object);
    OwnerViewMesh->SetOnlyOwnerSee(true); OwnerViewMesh->SetVisibility(false);
    OwnerViewMesh->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    OwnerViewMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); OwnerViewMesh->SetCastShadow(false);
    PumpVisual=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PumpVisual")); PumpVisual->SetupAttachment(OwnerViewMesh);
    BoltVisual=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoltVisual")); BoltVisual->SetupAttachment(OwnerViewMesh);
    WorldPump=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WorldPump")); WorldPump->SetupAttachment(Mesh);
    WorldBolt=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WorldBolt")); WorldBolt->SetupAttachment(Mesh);
    for (auto Part:{PumpVisual.Get(),BoltVisual.Get(),WorldPump.Get(),WorldBolt.Get()}) { Part->SetCollisionEnabled(ECollisionEnabled::NoCollision); Part->SetCastShadow(false); }
    PumpVisual->SetOnlyOwnerSee(true); BoltVisual->SetOnlyOwnerSee(true);
    PumpVisual->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    BoltVisual->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    PrimaryActorTick.TickGroup = TG_PostPhysics;
}
void APersonaProp::BeginPlay()
{
    if(HasAuthority()) if(auto D=APersonaTrialDirector::Get(GetWorld());D && D->Running() && (D->Run.TrialId==TEXT("Construction") || D->Run.TrialId==TEXT("Casino")) && FVector::DistSquared(GetActorLocation(),D->LiftBottom+FVector(0,0,700))<FMath::Square(8000.f)) TrialRun=D->Run.Id;
    Super::BeginPlay(); Mesh->SetIsReplicated(false); if (PersistentItemId.IsEmpty()) PersistentItemId = GetName();
    if (HasAuthority()) Quantity = FMath::Clamp(Quantity,1,StackLimit());
    OnRep_Item(); OnRep_Holder();
}
int32 APersonaProp::StackLimit() const { return Definition ? FMath::Max(1,Definition->MaxStack) : 1; }
FText APersonaProp::ItemName() const { return Definition ? Definition->DisplayName : FText::FromString(TEXT("Тестовый груз")); }
FVector APersonaProp::Grip(bool Left) const { FVector Base=Definition ? (Left ? Definition->LeftGrip : Definition->RightGrip) : (Left ? LeftGrip : RightGrip); return Holder && Definition && Definition->bShotgun ? Holder->Weapon->Grip(Left,Base) : Base; }
FTransform APersonaProp::CarryLocal() const
{
    FTransform Base=Definition ? FTransform(Definition->CarryRotation,Definition->CarryOffset) : FTransform(FVector(65,0,-23));
    return Holder && Definition && Definition->bShotgun ? Holder->Weapon->ViewTransform(Base) : Base;
}
void APersonaProp::OnRep_Item()
{
    if (Definition && Definition->Mesh)
    {
        Mesh->SetStaticMesh(Definition->Mesh); Mesh->SetWorldScale3D(FVector::OneVector);
        Mesh->EmptyOverrideMaterials();
    }
    OwnerViewMesh->SetStaticMesh(Mesh->GetStaticMesh());
    OwnerViewMesh->EmptyOverrideMaterials();
    for (int32 I=0; I<Mesh->GetNumMaterials(); ++I) OwnerViewMesh->SetMaterial(I,Mesh->GetMaterial(I));
    PumpVisual->SetStaticMesh(Definition ? Definition->PumpMesh : nullptr); WorldPump->SetStaticMesh(PumpVisual->GetStaticMesh());
    BoltVisual->SetStaticMesh(Definition ? Definition->BoltMesh : nullptr); WorldBolt->SetStaticMesh(BoltVisual->GetStaticMesh());
    OnRep_Holder();
    Mesh->SetUseCCD(true);
}
void APersonaProp::Tick(float Delta)
{
    Super::Tick(Delta);
    if (!Holder) { GuardPhysicsSweep(); return; }
    // The visible item of an abandoned body remains available for looting.
    Mesh->SetCollisionEnabled(Holder->bOffline && !bStowed ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
    if (!bStowed)
    {
        const FTransform Carry = Holder->GetCarryTransform();
        SetActorLocationAndRotation(Carry.GetLocation(),Carry.GetRotation(),false,nullptr,ETeleportType::TeleportPhysics);
    }
    // Possession/replication may arrive after Holder. Reconcile the visual once
    // available, then let the camera hierarchy update it without world-space lag.
    const bool Local = Holder->IsLocallyControlled() && !bStowed;
    if (Local && OwnerViewMesh->GetAttachParent() != Holder->Camera) OnRep_Holder();
    else if (!Local && OwnerViewMesh->GetAttachParent() != Mesh) OnRep_Holder();
    if (Local) { auto View=CarryLocal(); View.SetScale3D(Mesh->GetComponentScale()); OwnerViewMesh->SetRelativeTransform(View); }
    const float Now=GetWorld()->GetGameState() ? GetWorld()->GetGameState()->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    const float Pump=Holder->Weapon->Action==EPersonaWeaponAction::Pump ? FMath::Sin(FMath::Clamp((Now-Holder->Weapon->ActionStart)/(Definition ? Definition->PumpDuration : .45f),0.f,1.f)*PI)*-9.f : 0;
    PumpVisual->SetRelativeLocation(FVector(Pump,0,0)); WorldPump->SetRelativeLocation(FVector(Pump,0,0));
    BoltVisual->SetRelativeLocation(FVector(Pump*.7f,0,0)); WorldBolt->SetRelativeLocation(FVector(Pump*.7f,0,0));
}
FText APersonaProp::InteractionLabel_Implementation() const
{
    return FText::FromString(Holder && !Holder->bOffline ? TEXT("Занято") : FString::Printf(TEXT("E — %s  ×%d"),*ItemName().ToString(),Quantity));
}
void APersonaProp::Interact_Implementation(APersonaCharacter* C) { if (HasAuthority() && C) C->Interaction->Store(this); }
void APersonaProp::OnRep_Holder()
{
    bPhysicsHistory=false;
    Mesh->SetCollisionEnabled(Holder ? (Holder->bOffline && !bStowed ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision) : ECollisionEnabled::QueryAndPhysics);
    Mesh->SetSimulatePhysics(Holder == nullptr && !bInTransit);
    if (HasAuthority()) SetReplicateMovement(Holder == nullptr);
    Mesh->SetOwnerNoSee(Holder != nullptr); Mesh->SetVisibility(!bStowed);
    const bool Local = Holder && Holder->IsLocallyControlled() && !bStowed;
    OwnerViewMesh->AttachToComponent(Local ? static_cast<USceneComponent*>(Holder->Camera) : Mesh.Get(),FAttachmentTransformRules::KeepWorldTransform);
    FTransform View = Local ? CarryLocal() : FTransform::Identity;
    View.SetScale3D(Local ? Mesh->GetComponentScale() : FVector::OneVector);
    OwnerViewMesh->SetRelativeTransform(View);
    OwnerViewMesh->SetVisibility(Local);
    PumpVisual->SetVisibility(Local); BoltVisual->SetVisibility(Local);
    WorldPump->SetVisibility(!bStowed && !Local); WorldBolt->SetVisibility(!bStowed && !Local);
    if(!Holder && !bInTransit) { PreviousPhysicsTransform=Mesh->GetComponentTransform(); bPhysicsHistory=true; }
}
void APersonaProp::GuardPhysicsSweep()
{
    if(!HasAuthority() || bInTransit || !Mesh->IsSimulatingPhysics() || !Mesh->GetStaticMesh()) { bPhysicsHistory=false; return; }
    const FTransform Current=Mesh->GetComponentTransform();
    const FBox Bounds=Mesh->GetStaticMesh()->GetBoundingBox();
    const FVector Start=PreviousPhysicsTransform.TransformPosition(Bounds.GetCenter());
    const FVector End=Current.TransformPosition(Bounds.GetCenter());
    if(bPhysicsHistory && FVector::DistSquared(Start,End)>1.f)
    {
        const FQuat Rotation=FQuat::Slerp(PreviousPhysicsTransform.GetRotation(),Current.GetRotation(),.5f);
        const FVector Extent=Bounds.GetExtent()*Current.GetScale3D().GetAbs()*.98f;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PropPhysicsGuard),false,this);
        const FCollisionResponseParams Responses(Mesh->GetCollisionResponseToChannels());
        FHitResult Hit;
        bool Blocked=GetWorld()->SweepSingleByChannel(Hit,Start,End,Rotation,ECC_PhysicsBody,FCollisionShape::MakeBox(Extent),Query,Responses);
        bool CenterTrace=false;
        if(Blocked && Hit.bStartPenetrating)
        {
            // An object already touching the floor must still catch a wall
            // crossed this frame. The center trace is the conservative fallback.
            Blocked=GetWorld()->LineTraceSingleByChannel(Hit,Start,End,ECC_PhysicsBody,Query,Responses);
            CenterTrace=true;
        }
        if(Blocked && !Hit.bStartPenetrating && FVector::DotProduct(End-Start,Hit.Normal)<-.01f)
        {
            const float Clearance=CenterTrace ? FVector::DotProduct(Extent,Rotation.UnrotateVector(Hit.Normal).GetAbs()) : 0;
            const FVector SafeCenter=Hit.Location+Hit.Normal*(Clearance+1.f);
            const FVector At=SafeCenter-Current.GetRotation().RotateVector(Bounds.GetCenter()*Current.GetScale3D());
            FVector Velocity=Mesh->GetPhysicsLinearVelocity();
            const FVector SurfaceVelocity=Hit.GetComponent() ? Hit.GetComponent()->GetComponentVelocity() : FVector::ZeroVector;
            const float Inward=FVector::DotProduct(Velocity-SurfaceVelocity,Hit.Normal);
            if(Inward<0) Velocity-=Hit.Normal*(Inward*1.15f);
            SetActorLocation(At,false,nullptr,ETeleportType::TeleportPhysics);
            Mesh->SetPhysicsLinearVelocity(Velocity); ++PhysicsSweepCorrections; ForceNetUpdate();
        }
    }
    PreviousPhysicsTransform=Mesh->GetComponentTransform(); bPhysicsHistory=true;
}
void APersonaProp::Release(bool Throw)
{
    if (!HasAuthority() || !Holder) return;
    if(auto D=APersonaTrialDirector::Get(GetWorld());D && D->InRun(Holder) && D->Run.Lift!=EPersonaLiftPhase::Hub && (D->Run.TrialId==TEXT("Construction") || D->Run.TrialId==TEXT("Casino") || APersonaHeistDirector::IsHeist(D->Run.TrialId))) TrialRun=D->Run.Id;
    APersonaCharacter* Previous = Holder; const FVector Direction = Previous->GetBaseAimRotation().Vector();
    const FTransform Carry = Previous->GetCarryTransform();
    FTransform Safe;
    if(!FindSafePlacement(Carry,Previous->GetPawnViewLocation(),Safe,Previous))
    { Previous->Interaction->ClientFeedback(TEXT("Недостаточно места для предмета")); return; }
    Previous->Interaction->Remove(this);
    Holder = nullptr; bStowed = false; SetOwner(nullptr);
    SetActorLocationAndRotation(Safe.GetLocation(),Safe.GetRotation(),false,nullptr,ETeleportType::TeleportPhysics);
    OnRep_Holder();
    Mesh->SetPhysicsLinearVelocity(Previous->GetVelocity());
    if (Throw) Mesh->AddImpulse(Direction * ThrowImpulse,NAME_None,true);
    UAISense_Hearing::ReportNoiseEvent(this,GetActorLocation(),Throw ? 1.f : .3f,Previous,2000,TEXT("Prop"));
    ForceNetUpdate();
}
bool APersonaProp::FindSafePlacement(const FTransform& Desired,const FVector& Origin,FTransform& Result,AActor* Ignore) const
{
    if(!Mesh->GetStaticMesh()) return false;
    const FBox Bounds=Mesh->GetStaticMesh()->GetBoundingBox();
    const FVector Scale=Mesh->GetComponentScale().GetAbs();
    const FVector Extent=Bounds.GetExtent()*Scale+FVector(1.5);
    const FQuat Rotation=Desired.GetRotation();
    const FVector CenterOffset=Rotation.RotateVector(Bounds.GetCenter()*Scale);
    const auto Shape=FCollisionShape::MakeBox(Extent);
    FCollisionQueryParams Q(SCENE_QUERY_STAT(SafePropRelease),false,this); if(Ignore) Q.AddIgnoredActor(Ignore);
    const FCollisionResponseParams Responses(Mesh->GetCollisionResponseToChannels());
    const FVector Candidates[]={Desired.GetLocation(),Origin,Origin+FVector(0,0,30),
        Origin+Rotation.GetRightVector()*65,Origin-Rotation.GetRightVector()*65,Origin-Rotation.GetForwardVector()*55};
    for(const FVector& Candidate:Candidates)
    {
        FHitResult Hit;
        const FVector Start=Origin+CenterOffset, End=Candidate+CenterOffset;
        GetWorld()->SweepSingleByChannel(Hit,Start,End,Rotation,ECC_PhysicsBody,Shape,Q,Responses);
        FVector Center=Hit.bBlockingHit ? Hit.Location+Hit.Normal*2 : End;
        if(Hit.bStartPenetrating)
        {
            // Long objects can overlap a nearby wall even at the eye anchor.
            // Only accept a clear final pose reachable by the release origin;
            // this permits a drop behind/alongside the holder, never through a wall.
            FHitResult Barrier;
            if(GetWorld()->LineTraceSingleByChannel(Barrier,Origin,End,ECC_PhysicsBody,Q,Responses)) continue;
            Center=End;
        }
        if(GetWorld()->OverlapBlockingTestByChannel(Center,Rotation,ECC_PhysicsBody,Shape,Q,Responses)) continue;
        Result=Desired; Result.SetLocation(Center-CenterOffset); return true;
    }
    return false;
}
bool APersonaProp::EnsureSafePlacement()
{
    if(!HasAuthority() || Holder || bInTransit) return true;
    FTransform Safe;
    if(FindSafePlacement(GetActorTransform(),GetActorLocation(),Safe))
    { SetActorTransform(Safe,false,nullptr,ETeleportType::TeleportPhysics); return true; }
    // Older saves may contain an embedded body. Test bounded nearby origins,
    // rather than enabling simulation in an intersecting pose.
    for(float Height:{30.f,75.f,150.f})
        for(FVector Offset:{FVector(0,0,Height),FVector(75,0,Height),FVector(-75,0,Height),FVector(0,75,Height),FVector(0,-75,Height)})
        {
            FTransform Candidate=GetActorTransform(); Candidate.AddToTranslation(Offset);
            if(FindSafePlacement(Candidate,Candidate.GetLocation(),Safe))
            { SetActorTransform(Safe,false,nullptr,ETeleportType::TeleportPhysics); return true; }
        }
    Mesh->SetSimulatePhysics(false);
    UE_LOG(LogTemp,Warning,TEXT("PERSONA prop %s retained without simulation: no safe restored position"),*PersistentItemId);
    return false;
}
void APersonaProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps); DOREPLIFETIME(APersonaProp,Holder);
    DOREPLIFETIME(APersonaProp,Definition); DOREPLIFETIME(APersonaProp,Quantity); DOREPLIFETIME(APersonaProp,bStowed);
    DOREPLIFETIME(APersonaProp,WeaponState); DOREPLIFETIME(APersonaProp,bInTransit); DOREPLIFETIME(APersonaProp,PersistentItemId);
}

void UPersonaInteraction::ServerUseRation_Implementation(APersonaProp* Expected)
{
    UseConsumable(Expected);
}
void UPersonaInteraction::UseConsumable(APersonaProp* Expected)
{
    auto C=Cast<APersonaCharacter>(GetOwner());
    if(!C || !C->HasAuthority() || !C->IsAlive() || C->bTransit || bCarryingFlag || !IsValid(Expected) || Expected!=Held || Expected->Holder!=C || !Expected->Definition || Expected->Quantity<1) return;
    const auto D=Expected->Definition;
    auto Kind=D->UseKind;
    float Amount=D->UseAmount;
    if(Kind==EPersonaUseKind::None && D->GetFName()==TEXT("DA_Ration")) { Kind=EPersonaUseKind::Food; Amount=40; }
    if(Kind==EPersonaUseKind::None && D->GetFName()==TEXT("DA_Flask")) { Kind=EPersonaUseKind::Water; Amount=45; }
    const auto V=C->GetVitals(); auto ASC=C->GetAbilitySystemComponent();
    if(Kind==EPersonaUseKind::Health)
    {
        if(V->GetHealth()>=V->GetMaxHealth()) { ClientFeedback(TEXT("Здоровье уже полное")); return; }
        ASC->SetNumericAttributeBase(UPersonaAttributes::GetHealthAttribute(),FMath::Min(V->GetMaxHealth(),V->GetHealth()+Amount));
    }
    else if(Kind==EPersonaUseKind::Food)
    {
        if(V->GetHunger()>=100) return;
        ASC->SetNumericAttributeBase(UPersonaAttributes::GetHungerAttribute(),FMath::Min(100.f,V->GetHunger()+Amount));
    }
    else if(Kind==EPersonaUseKind::Water) { if(C->Water>=100) return; C->Water=FMath::Min(100.f,C->Water+Amount); }
    else return;
    if(--Expected->Quantity==0) { Remove(Expected); Expected->Destroy(); } else Expected->ForceNetUpdate();
    C->ForceNetUpdate();
}
void UPersonaInteraction::BeginDrop()
{
    if (bCarryingFlag) { ServerRelease(false); return; }
    auto C=Cast<APersonaCharacter>(GetOwner()); if (!Held || LootTarget || !C || !C->IsAlive() || C->bTransit || C->Vehicle || C->CasinoTable || C->CasinoCashier) return;
    FTransform Placement; bool Valid=false;
    if(FindCookwarePlacement(Placement,Valid)) { CancelActions(); ServerPlaceCookware(Held); return; }
    bCharging=true; ChargeStart=GetWorld()->GetTimeSeconds(); ChargedItem=Held; ServerCharge(true);
}
float UPersonaInteraction::ThrowAlpha() const { return bCharging ? FMath::Clamp(float(GetWorld()->GetTimeSeconds()-ChargeStart-.2)/1.f,0.f,1.f) : 0.f; }
void UPersonaInteraction::EndDrop() { if (bCharging) ServerCharge(false); bCharging=false; ChargedItem.Reset(); }
void UPersonaInteraction::CancelActions()
{
    if (bCharging) ServerCharge(false,true); bCharging=false; ChargedItem.Reset();
    if (auto C=Cast<APersonaCharacter>(GetOwner())) C->Weapon->Cancel();
    if(GetOwner()->HasAuthority()) { ServerChargeStart=-1; ServerChargedItem.Reset(); }
}
void UPersonaInteraction::ServerCharge_Implementation(bool Begin,bool Cancel)
{
    auto C=Cast<APersonaCharacter>(GetOwner());
    if (Begin) { if (C && C->IsAlive() && !C->bTransit && !C->Vehicle && Held) { ServerChargeStart=GetWorld()->GetTimeSeconds(); ServerChargedItem=Held; C->Weapon->Cancel(); } return; }
    if (!Cancel && C && C->IsAlive() && !C->bTransit && !C->Vehicle && Held && ServerChargedItem==Held && ServerChargeStart>=0)
    {
        const float Duration=GetWorld()->GetTimeSeconds()-ServerChargeStart;
        Held->ThrowImpulse=FMath::Lerp(200.f,1000.f,FMath::Clamp((Duration-.2f),0.f,1.f));
        ReleaseHeld(Duration>=.2f);
    }
    ServerChargeStart=-1; ServerChargedItem.Reset();
}
void UPersonaInteraction::ClientOpenLoot_Implementation(AActor* Target,FName Part)
{
    if(!Target) { CloseLoot(); return; }
    CancelActions(); LootTarget=Target; LootPart=Part;
    if (auto C=Cast<APersonaCharacter>(GetOwner())) if (auto PC=Cast<APlayerController>(C->Controller))
    { PC->SetIgnoreLookInput(true); PC->bShowMouseCursor=true; PC->SetInputMode(FInputModeGameAndUI()); }
}
void UPersonaInteraction::CloseLoot()
{
    if(LootTarget) ServerCloseLoot(LootTarget,LootPart);
    LootTarget=nullptr; LootPart=NAME_None;
    if (auto C=Cast<APersonaCharacter>(GetOwner())) if (auto PC=Cast<APlayerController>(C->Controller))
    { PC->ResetIgnoreMoveInput(); PC->ResetIgnoreLookInput(); PC->bShowMouseCursor=false; PC->SetInputMode(FInputModeGameOnly()); }
}
void UPersonaInteraction::ServerCloseLoot_Implementation(AActor* Target,FName Part)
{
    if(auto H=Cast<APersonaHubObject>(Target)) H->ReleaseViewer(Cast<APersonaCharacter>(GetOwner()),Part);
}
bool UPersonaInteraction::CanReachLoot(AActor* Target) const
{
    auto C=Cast<APersonaCharacter>(GetOwner()); if(!C || !C->IsAlive() || C->bTransit || !IsValid(Target)) return false;
    const FVector Eye=C->GetPawnViewLocation();
    if(auto Body=Cast<APersonaCharacter>(Target); Body && (Body->bNPC || Body->bDryCollapse || GetWorld()->GetMapName().Contains(TEXT("L_SectorBattle"))) && Body->bDead)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(CorpseLootReach),false,C);
        for(auto Item:Slots) if(Item) Query.AddIgnoredActor(Item);
        const auto Mesh=Body->GetMesh();
        const float LimitSquared=FMath::Square(CorpseLootReach+100.f);
        const FVector Closest=Mesh->Bounds.GetBox().GetClosestPointTo(Eye);
        if(FVector::DistSquared(Eye,Closest)>LimitSquared) return false;
        // A dead actor's old capsule is not the visible corpse. Test its current
        // mesh and several body points so partial cover does not close the UI.
        if(VisibleLootPoint(GetWorld(),Eye,Closest,Target,Query)) return true;
        for(FName Bone:{FName(TEXT("pelvis")),FName(TEXT("spine_02")),FName(TEXT("head")),FName(TEXT("hand_l")),FName(TEXT("hand_r")),FName(TEXT("foot_l")),FName(TEXT("foot_r"))})
        {
            if(Mesh->GetBoneIndex(Bone)==INDEX_NONE) continue;
            const FVector Point=Mesh->GetBoneLocation(Bone);
            if(FVector::DistSquared(Eye,Point)<=LimitSquared && VisibleLootPoint(GetWorld(),Eye,Point,Target,Query)) return true;
        }
        return false;
    }
    const FBox Bounds=Target->GetComponentsBoundingBox(true);
    const FVector Closest=Bounds.IsValid ? Bounds.GetClosestPointTo(Eye) : Target->GetActorLocation();
    if(FVector::DistSquared(Eye,Closest)>FMath::Square(Reach+100)) return false;
    FHitResult Hit; FCollisionQueryParams Q(SCENE_QUERY_STAT(LootReach),false,C); if (Held) Q.AddIgnoredActor(Held);
    return !GetWorld()->LineTraceSingleByChannel(Hit,Eye,Closest,ECC_Visibility,Q) || Hit.GetActor()==Target;
}
void UPersonaInteraction::ServerLoot_Implementation(AActor* Target,int32 Index,bool Deposit,const FString& ExpectedId,FName Part)
{
    auto C=Cast<APersonaCharacter>(GetOwner()); if(!C || !CanReachLoot(Target) || ExpectedId.IsEmpty()) return;
    auto L=Target->FindComponentByClass<UPersonaLoot>(); if (!L) return;
    if (auto Body=Cast<APersonaCharacter>(Target); Body && !Body->bDead) return;
    if(auto H=Cast<APersonaHubObject>(Target); H && (!H->Definition || (H->Definition->Kind!=EPersonaHubKind::Storage && H->Definition->Kind!=EPersonaHubKind::Sink && H->PersistentId!=TEXT("MigrationStorage")))) return;
    if(auto H=Cast<APersonaHubObject>(Target); H && H->HasCompartments() && !H->HasViewer(C,Part)) return;
    auto Entries=L->Contents(Part); if(!Entries) return;
    if (Deposit)
    { if(Slots.IsValidIndex(Index) && Slots[Index] && Slots[Index]->PersistentItemId==ExpectedId) { CancelActions(); L->Deposit(C,Index,Part); } }
    else { Index=Entries->IndexOfByPredicate([&](const auto& R){return R.Id==ExpectedId;}); if(Index!=INDEX_NONE) L->Take(C,Index,Part); }
}
APersonaDoor::APersonaDoor()
{
    bReplicates = true;
    Hinge = CreateDefaultSubobject<USceneComponent>(TEXT("Hinge")); SetRootComponent(Hinge);
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); Mesh->SetupAttachment(Hinge);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube"));
    Mesh->SetStaticMesh(Cube.Object); Mesh->SetRelativeLocation(FVector(0, 65, 120)); Mesh->SetRelativeScale3D(FVector(.18f, 1.3f, 2.4f));
    Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
}
FText APersonaDoor::InteractionLabel_Implementation() const { return FText::FromString(bOpen ? TEXT("E - close") : TEXT("E - open")); }
void APersonaDoor::Interact_Implementation(APersonaCharacter* C) { if (HasAuthority()) { bOpen = !bOpen; OnRep_Open(); ForceNetUpdate(); } }
void APersonaDoor::OnRep_Open()
{
    const FRotator Rotation(0, bOpen ? -95 : 0, 0);
    Mesh->SetRelativeRotation(Rotation);
    Mesh->SetRelativeLocation(Rotation.RotateVector(FVector(0,65,120)));
}
void APersonaDoor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const { Super::GetLifetimeReplicatedProps(OutLifetimeProps); DOREPLIFETIME(APersonaDoor, bOpen); }
APersonaTerminal::APersonaTerminal()
{
    bReplicates = true; Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh")); SetRootComponent(Mesh);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube"));
    Mesh->SetStaticMesh(Cube.Object); Mesh->SetWorldScale3D(FVector(.5f, .7f, 1.4f));
}
FText APersonaTerminal::InteractionLabel_Implementation() const { return FText::FromString(bGoToTrial ? TEXT("E - enter test chamber (host)") : TEXT("E - return to hub (host)")); }
void APersonaTerminal::Interact_Implementation(APersonaCharacter* C)
{
    if (auto PC = C ? Cast<APersonaPlayerController>(C->GetController()) : nullptr; PC && PC->IsHost())
        if (auto GM = GetWorld()->GetAuthGameMode<APersonaGameMode>()) GM->Travel(bGoToTrial);
}
