#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "PersonaAttributes.h"
#include "PersonaInteraction.h"
#include "PersonaHub.h"
#include "PersonaHeists.h"
#include "PersonaHeistVehicle.h"
#include "PersonaLoot.h"
#include "PersonaProgression.h"
#include "PersonaCasinoTables.h"
#include "PersonaSave.h"
#include "PersonaBattle.h"
#include "PersonaAI.h"
#include "AbilitySystemComponent.h"
#include "BrainComponent.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"

namespace
{
bool AdminMove(APersonaCharacter* C,const FVector& Desired)
{
    if(!C || !C->IsAlive() || C->bTransit)return false;
    if(C->Vehicle)C->Vehicle->Exit(C,true);
    if(C->Vehicle)return false;
    FVector At=Desired;
    if(!C->GetWorld()->FindTeleportSpot(C,At,C->GetActorRotation()))return false;
    C->GetCharacterMovement()->StopMovementImmediately();C->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
    return C->TeleportTo(At,C->GetActorRotation(),false,false);
}
bool AdminCarSpace(APersonaCharacter* C,FTransform& Result)
{
    if(!C)return false;auto W=C->GetWorld();
    FCollisionQueryParams Q(SCENE_QUERY_STAT(AdminCarPlacement),false,C);
    const FRotator Yaw(0,C->GetControlRotation().Yaw,0);
    for(int32 I=0;I<16;++I)
    {
        const float Angle=Yaw.Yaw+I*45.f;const float Radius=650+(I/8)*450;
        const FVector XY=C->GetActorLocation()+FVector(FMath::Cos(FMath::DegreesToRadians(Angle))*Radius,FMath::Sin(FMath::DegreesToRadians(Angle))*Radius,0);
        FHitResult Floor;if(!W->LineTraceSingleByChannel(Floor,XY+FVector(0,0,350),XY-FVector(0,0,700),ECC_Visibility,Q) || Floor.ImpactNormal.Z<.95f)continue;
        const FVector At=Floor.ImpactPoint+FVector(0,0,15);bool Supported=true;
        for(int32 X:{-242,250})for(int32 Y:{-88,88})
        {
            const FVector Corner=At+Yaw.RotateVector(FVector(X,Y,0));FHitResult Hit;
            if(!W->LineTraceSingleByChannel(Hit,Corner+FVector(0,0,50),Corner-FVector(0,0,65),ECC_Visibility,Q) || Hit.ImpactNormal.Z<.95f || FMath::Abs(Hit.ImpactPoint.Z-Floor.ImpactPoint.Z)>18)Supported=false;
        }
        if(!Supported || W->OverlapBlockingTestByChannel(At+Yaw.RotateVector(FVector(4,0,80)),Yaw.Quaternion(),ECC_Pawn,FCollisionShape::MakeBox(FVector(262,105,73)),Q))continue;
        Result=FTransform(Yaw,At);return true;
    }
    return false;
}
}
void APersonaCharacter::OnRep_AdminFly()
{
    if(!IsAlive() || Vehicle)return;
    SetActorEnableCollision(!bAdminFly);GetCharacterMovement()->SetMovementMode(bAdminFly?MOVE_Flying:MOVE_Walking);
}
void APersonaPlayerController::TickAdmin(float)
{
    auto C=Cast<APersonaCharacter>(GetPawn());if(!C)return;
    if(GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>()->Locked())
    {
        bAdminLaunchPending=false;
        for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC)
        {I->bAdminGod=I->bAdminFreezeVitals=false;if(I->bAdminFly){I->bAdminFly=false;I->OnRep_AdminFly();I->ForceNetUpdate();}}
        return;
    }
    if(!bAdminLaunchPending)return;
    auto D=APersonaTrialDirector::Get(GetWorld());
    if(!D || D->Run.Phase!=EPersonaTrialPhase::Accepted || D->Run.Lift!=EPersonaLiftPhase::Hub || GetWorld()->GetTimeSeconds()>AdminLaunchDeadline)
    {bAdminLaunchPending=false;AdminResult=TEXT("Отправление отменено либо истекло ожидание загрузки. Можно повторить запуск.");return;}
    if(!D->ArenaReady())return;
    for(FConstPlayerControllerIterator I=GetWorld()->GetPlayerControllerIterator();I;++I)
        if(auto PC=Cast<APersonaPlayerController>(I->Get());PC && PC->GetPawn() && !PC->bArenaReady)return;
    bAdminLaunchPending=false;ServerAdminAction_Implementation(TEXT("gather"),TEXT(""),0,-1);D->UseLift(C);
    AdminResult=D->Run.Lift==EPersonaLiftPhase::Descending?TEXT("Группа отправлена на испытание."):TEXT("Лифт отклонил отправление. Проверьте груз и машину на платформе.");
}
void APersonaPlayerController::ServerAdminAction_Implementation(const FString& Action,const FString& Argument,int32 Value,int32 PlayerId)
{
    auto Own=Cast<APersonaCharacter>(GetPawn());
    if(!IsHost() || !Own || Action.Len()>40 || Argument.Len()>256 || GetGameInstance()->GetSubsystem<UPersonaBattleSubsystem>()->Locked())return;
    auto C=Own;
    if(PlayerId>=0)
    {
        C=nullptr;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && !I->bOffline && I->GetPlayerState() && I->GetPlayerState()->GetPlayerId()==PlayerId){C=*I;break;}
        if(!C){AdminResult=TEXT("Игрок уже отключился.");return;}
    }
    auto D=APersonaTrialDirector::Get(GetWorld());auto H=APersonaHeistDirector::Get(GetWorld());
    auto Save=GetGameInstance()->GetSubsystem<UPersonaSaveSubsystem>();
    auto Done=[&](const FString& Message)
    {
        AdminResult=Message;if(Save){if(!Save->Active)Save->SaveWorld();if(Save->Active)Save->Active->AdminUsed=true;}
        UE_LOG(LogTemp,Display,TEXT("PERSONA ADMIN %s target=%s: %s"),*Action,*C->PersistentId,*Message);
    };
    auto Fail=[&](const FString& Message){AdminResult=Message;};
    if(Action==TEXT("give"))
    {
        auto Catalog=UPersonaItemCatalog::Get();auto Item=Catalog?Catalog->Find(Argument):nullptr;
        if(!Item || Value<1 || Value>9999 || !C->IsAlive() || C->bTransit || Item->MaxStack<1){Fail(TEXT("Неверный предмет, количество или состояние игрока."));return;}
        int32 Left=Value,Placed=0,Stacks=0;
        while(Left>0 && Stacks++<128)
        {
            FPersonaInventoryRecord R;R.Definition=Argument;R.Quantity=FMath::Min(Left,Item->MaxStack);
            FTransform At=C->GetActorTransform();At.AddToTranslation(C->GetActorForwardVector()*110);
            auto P=UPersonaLoot::Spawn(GetWorld(),R,At);if(!P)break;C->Interaction->Store(P);
            if(IsValid(P) && !P->Holder)
            {
                bool Safe=false;
                for(int32 I=0;I<80 && !Safe;++I)
                {
                    const float Angle=I*2.39996f,Radius=110+15*I;
                    const FVector Start=C->GetActorLocation()+FVector(FMath::Cos(Angle)*Radius,FMath::Sin(Angle)*Radius,120);
                    FHitResult Floor;FCollisionQueryParams Q(SCENE_QUERY_STAT(AdminItemFloor),false,C);Q.AddIgnoredActor(P);
                    if(!GetWorld()->LineTraceSingleByChannel(Floor,Start,Start-FVector(0,0,700),ECC_Visibility,Q) || Floor.ImpactNormal.Z<.6f)continue;
                    FTransform Candidate=At;Candidate.SetLocation(Floor.ImpactPoint+FVector(0,0,P->Mesh->Bounds.BoxExtent.Z+8));FTransform Clear;
                    if(P->FindSafePlacement(Candidate,Start,Clear)){P->SetActorTransform(Clear,false,nullptr,ETeleportType::TeleportPhysics);P->OnRep_Holder();Safe=true;}
                }
                if(!Safe){P->Destroy();break;}
            }
            Left-=R.Quantity;Placed+=R.Quantity;
        }
        Done(FString::Printf(TEXT("Выдано: %s ×%d / %d"),*Item->DisplayName.ToString(),Placed,Value));return;
    }
    if(Action==TEXT("heal"))
    {if(C->Vehicle && !C->IsAlive())C->Vehicle->Exit(C,true);if(!C->IsAlive())C->ReviveAt(C->GetActorLocation()+FVector(0,0,100));C->SetVitals(C->GetVitals()->GetMaxHealth(),100,100);C->Water=100;C->bDryCollapse=false;Done(TEXT("Игрок восстановлен."));return;}
    if(Action==TEXT("god")){C->bAdminGod=!C->bAdminGod;Done(C->bAdminGod?TEXT("Бессмертие включено."):TEXT("Бессмертие выключено."));return;}
    if(Action==TEXT("vitals")){C->bAdminFreezeVitals=!C->bAdminFreezeVitals;Done(C->bAdminFreezeVitals?TEXT("Расход сил, еды и воды остановлен."):TEXT("Обычный расход восстановлен."));return;}
    if(Action==TEXT("fly"))
    {
        if(!C->IsAlive() || C->bTransit || C->Vehicle){Fail(TEXT("Полёт доступен живому игроку вне машины и поездки лифта."));return;}
        if(C->bAdminFly)
        {FCollisionQueryParams Q(SCENE_QUERY_STAT(AdminEndFly),false,C);if(GetWorld()->OverlapBlockingTestByChannel(C->GetActorLocation(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(C->GetCapsuleComponent()->GetScaledCapsuleRadius(),C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),Q)){Fail(TEXT("Сначала вылетите из стены на свободное место."));return;}}
        C->bAdminFly=!C->bAdminFly;C->OnRep_AdminFly();C->ForceNetUpdate();Done(C->bAdminFly?TEXT("Полёт включён: WASD, Space вверх, Ctrl вниз."):TEXT("Полёт выключен."));return;
    }
    if(Action==TEXT("damage")){UGameplayStatics::ApplyDamage(C,25,this,Own,UDamageType::StaticClass());Done(TEXT("Применён тестовый урон 25 (учитывает бессмертие)."));return;}
    if(Action==TEXT("clear_inventory"))
    {C->Interaction->CancelActions();for(auto P:C->Interaction->Slots)if(P)P->Destroy();C->Interaction->Slots.Init(nullptr,PersonaInventory::SlotCount);C->Interaction->Held=nullptr;C->ForceNetUpdate();Done(TEXT("Инвентарь очищен."));return;}
    if(Action==TEXT("bring") || Action==TEXT("goto") || Action==TEXT("teleport"))
    {
        auto Target=Action==TEXT("goto")?Own:C;FVector At;
        if(Action==TEXT("bring"))At=Own->GetActorLocation()+Own->GetActorRightVector()*160;
        else if(Action==TEXT("goto"))At=C->GetActorLocation()+C->GetActorRightVector()*160;
        else if(Argument==TEXT("lift") && D && D->Platform)At=D->Platform->GetActorLocation()+FVector(100,100,100);
        else if(Argument==TEXT("terminal"))
        {bool Found=false;for(TActorIterator<APersonaHubObject>I(GetWorld());I;++I)if(I->Definition && I->Definition->Kind==EPersonaHubKind::Terminal){At=I->GetActorLocation()-I->GetActorForwardVector()*160+FVector(0,0,100);Found=true;break;}if(!Found){Fail(TEXT("Терминал не найден."));return;}}
        else{Fail(TEXT("Точка перемещения недоступна."));return;}
        if(AdminMove(Target,At))Done(TEXT("Игрок перемещён."));else Fail(TEXT("В выбранном месте нет свободного прохода либо игрок в пути."));return;
    }
    if(Action==TEXT("accept") || Action==TEXT("start"))
    {
        if(!D || !D->FindTrial(FName(*Argument)) || !D->FindTrial(FName(*Argument))->bAvailable){Fail(TEXT("Испытание недоступно."));return;}
        if(!D->Running())D->AcceptTrial(this,FName(*Argument),true);
        if(D->Run.TrialId!=FName(*Argument) || D->Run.Phase!=EPersonaTrialPhase::Accepted || D->Run.Lift!=EPersonaLiftPhase::Hub){Fail(TEXT("Сначала завершите или прервите текущее испытание."));return;}
        if(Action==TEXT("start")){bAdminLaunchPending=true;AdminLaunchDeadline=GetWorld()->GetTimeSeconds()+60;Done(TEXT("Загрузка испытания. Группа отправится после готовности всех клиентов."));}
        else Done(TEXT("Испытание принято. Можно отправиться обычным лифтом."));return;
    }
    if(Action==TEXT("gather"))
    {
        if(!D || !D->Platform || D->Run.Lift==EPersonaLiftPhase::Descending || D->Run.Lift==EPersonaLiftPhase::Ascending){Fail(TEXT("Дождитесь остановки лифта."));return;}
        int32 N=0;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(!I->bNPC && !I->bOffline && I->IsAlive())
        {if(I->bAdminFly){I->bAdminFly=false;I->OnRep_AdminFly();}if(AdminMove(*I,D->Platform->GetActorLocation()+FVector((N%2)?120:-120,(N/2)?120:-120,100)))++N;}
        Done(FString::Printf(TEXT("На платформу перемещено игроков: %d."),N));return;
    }
    if(Action==TEXT("lift")){if(D)D->UseLift(Own);Done(TEXT("Лифту отправлена обычная команда; действуют проверки посадки и груза."));return;}
    if(Action==TEXT("abort"))
    {if(!D || !D->Running()){Fail(TEXT("Активного испытания нет."));return;}bAdminLaunchPending=false;if(H)H->bAdminFreezeClock=false;D->FinishRun(false);Done(TEXT("Испытание прервано. Не вывезенная добыча потеряна."));return;}
    if(Action==TEXT("skip_wait"))
    {if(D){D->ForestAvailableAt=0;if(D->Run.Phase==EPersonaTrialPhase::Intermission)D->PhaseEnd=GetWorld()->GetTimeSeconds();D->ForceNetUpdate();}Done(TEXT("Ожидание леса / текущий перерыв сняты."));return;}
    if(Action==TEXT("spawn_car"))
    {
        if(!D || !C->IsAlive() || C->bTransit || C->Vehicle){Fail(TEXT("Выйдите из машины и дождитесь прибытия."));return;}
        const bool Hub=D->Run.Lift==EPersonaLiftPhase::Hub;int32 Count=0;for(TActorIterator<APersonaHeistVehicle>I(GetWorld());I;++I)if(I->Owned)++Count;
        if(Hub && Count>=4){Fail(TEXT("В хабе уже четыре машины. Удалите пустую машину для нового теста."));return;}
        FTransform At;if(!AdminCarSpace(C,At)){Fail(TEXT("Рядом нет свободного участка пола 5 × 2 м. Перейдите на открытое место."));return;}
        FActorSpawnParameters Params;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
        auto Car=GetWorld()->SpawnActor<APersonaHeistVehicle>(APersonaHeistVehicle::StaticClass(),At,Params);if(!Car){Fail(TEXT("Спавн машины отклонён из-за пересечения."));return;}
        Car->Owned=Hub;Car->Locked=Argument==TEXT("locked");Car->TrialRun=Hub?FString():D->Run.Id;Car->ForceNetUpdate();Done(TEXT("Машина создана: ")+Car->VehicleId.Left(8));return;
    }
    if(Action.StartsWith(TEXT("car_")))
    {
        auto Car=APersonaHeistVehicle::Find(GetWorld(),Argument);if(!Car){Fail(TEXT("Машина больше не существует."));return;}
        if(Action==TEXT("car_goto")){if(AdminMove(C,Car->Marker(TEXT("Entry0"))+FVector(0,0,100)))Done(TEXT("Игрок у машины."));else Fail(TEXT("Место выхода занято."));return;}
        if(Car->LiftMounted){Fail(TEXT("Дождитесь прибытия лифта."));return;}
        if(Action==TEXT("car_unlock")){Car->Locked=false;Car->HackPhase=2;Car->HackOwner.Reset();Car->ForceNetUpdate();Done(TEXT("Машина отперта."));return;}
        if(Action==TEXT("car_stop")){Car->Input=FPersonaVehicleInput();Car->Engine=false;Car->Gear=0;Car->Handbrake=true;Car->GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);Car->GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);Car->ForceNetUpdate();Done(TEXT("Машина остановлена, ручник включён."));return;}
        for(auto Rider:Car->Seats)if(Rider){Fail(TEXT("Сначала все пассажиры должны выйти из машины."));return;}
        if(Action==TEXT("car_delete")){Car->Destroy();Done(TEXT("Пустая машина удалена вместе с содержимым багажника."));return;}
        if(Action==TEXT("car_reset"))
        {
            FHitResult Floor;FCollisionQueryParams Q(SCENE_QUERY_STAT(AdminResetCar),false,Car);const auto Pos=Car->GetActorLocation();
            if(!GetWorld()->LineTraceSingleByChannel(Floor,Pos+FVector(0,0,250),Pos-FVector(0,0,600),ECC_Visibility,Q) || Floor.ImpactNormal.Z<.95f){Fail(TEXT("Под машиной нет подходящего пола."));return;}
            FPersonaVehicleRecord Record;Car->Capture(Record);Record.Transform=FTransform(FRotator(0,Car->GetActorRotation().Yaw,0),Floor.ImpactPoint+FVector(0,0,15));Record.Velocity=Record.AngularVelocity=FVector::ZeroVector;Record.Engine=false;Record.Gear=0;Record.Handbrake=true;
            Car->Restore(Record);Done(TEXT("Машина поставлена на колёса и остановлена."));return;
        }
    }
    if(Action==TEXT("spawn_npc"))
    {
        auto GM=GetWorld()->GetAuthGameMode<APersonaGameMode>();if(!GM || !GM->NPCClass || Value<1 || Value>10){Fail(TEXT("Класс NPC недоступен."));return;}
        int32 Spawned=0;for(int32 I=0;I<Value;++I)
        {
            FVector At=C->GetActorLocation()+C->GetActorForwardVector()*(350+(I/3)*130)+C->GetActorRightVector()*((I%3-1)*150);
            FHitResult Floor;FCollisionQueryParams Q(SCENE_QUERY_STAT(AdminNPC),false,C);if(!GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,200),At-FVector(0,0,500),ECC_Visibility,Q))continue;At=Floor.ImpactPoint+FVector(0,0,95);
            FActorSpawnParameters Params;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
            if(auto NPC=GetWorld()->SpawnActor<APersonaCharacter>(GM->NPCClass,At,FRotator::ZeroRotator,Params)){NPC->PersistentId=(D && D->Running()?D->Run.Id+TEXT("_guard_"):TEXT("Admin_"))+FGuid::NewGuid().ToString();NPC->SpawnDefaultController();++Spawned;}
        }
        Done(FString::Printf(TEXT("Создано NPC: %d."),Spawned));return;
    }
    if(Action==TEXT("kill_npcs") || Action==TEXT("ai"))
    {
        bool Resume=false;if(Action==TEXT("ai"))for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->bNPC && I->ActorHasTag(TEXT("AdminAIPaused")))Resume=true;
        int32 Count=0;for(TActorIterator<APersonaCharacter>I(GetWorld());I;++I)if(I->bNPC && I->IsAlive())
        {
            if(Action==TEXT("kill_npcs")){if(FVector::DistSquared(I->GetActorLocation(),Own->GetActorLocation())>FMath::Square(15000.f))continue;I->bAdminGod=false;UGameplayStatics::ApplyDamage(*I,I->GetVitals()->GetMaxHealth()*10,this,Own,UDamageType::StaticClass());}
            else if(auto AI=Cast<AAIController>(I->Controller)){if(AI->BrainComponent){if(Resume){AI->BrainComponent->RestartLogic();I->Tags.Remove(TEXT("AdminAIPaused"));}else{AI->StopMovement();AI->BrainComponent->StopLogic(TEXT("Admin panel"));I->Tags.AddUnique(TEXT("AdminAIPaused"));}}}
            ++Count;
        }
        Done(FString::Printf(TEXT("Обработано NPC: %d%s"),Count,Action==TEXT("ai")?(Resume?TEXT(" · ИИ включён"):TEXT(" · ИИ остановлен")):TEXT("")));return;
    }
    if(Action==TEXT("cleanup"))
    {TArray<APersonaProp*> Remove;for(TActorIterator<APersonaProp>I(GetWorld());I;++I)if(!I->Holder && !I->bInTransit && FVector::DistSquared(I->GetActorLocation(),Own->GetActorLocation())<FMath::Square(1000.f))Remove.Add(*I);for(auto P:Remove)P->Destroy();Done(FString::Printf(TEXT("Удалено предметов: %d."),Remove.Num()));return;}
    if(Action==TEXT("save")){if(Save && Save->SaveWorld())Done(TEXT("Сектор сохранён."));else Fail(TEXT("Сохранение не выполнено: ")+(Save?Save->LastError:FString()));return;}
    if(Action==TEXT("recon")){if(H){H->Recon=FMath::Clamp(Value,0,7);H->Capture();Done(TEXT("Разведка банка обновлена."));}return;}
    if(Action==TEXT("casino_wins") || Action==TEXT("casino_reset") || Action==TEXT("workbench_reset"))
    {
        auto P=APersonaProgression::Get(GetWorld());if(!P){Fail(TEXT("Прогресс хаба недоступен."));return;}
        if(Action==TEXT("workbench_reset")){P->Installed=P->Delivered=0;P->Refresh();}
        else if(Action==TEXT("casino_wins")){P->CasinoWins=31;if(P->State.RewardOwner.IsEmpty() && !(P->Delivered&2))P->State.RewardOwner=C->PersistentId;}
        else{for(TActorIterator<APersonaCasinoTable>I(GetWorld());I;++I)I->ResetRound();for(auto& R:P->State.Tables)if(!APersonaCasinoTable::Get(GetWorld(),R.Table)){for(auto& S:R.Players){S.Pending+=S.Reserved+(!R.Settled?S.Spent:0);S.Reserved=S.Spent=0;S.InRound=S.Ready=S.Fold=false;S.Cards.Reset();}R.Phase=0;R.Round.Reset();R.Settled=true;R.Remaining=0;}P->CasinoWins=0;P->State.Round=FPersonaCasinoRound();P->State.RewardOwner.Reset();P->State.RewardItem.Reset();}
        P->ForceNetUpdate();Done(TEXT("Тестовый прогресс обновлён."));return;
    }
    if(!H || !D || D->Run.Phase!=EPersonaTrialPhase::Heist || D->Run.Lift!=EPersonaLiftPhase::Arena){Fail(TEXT("Это действие доступно в активном ограблении после прибытия."));return;}
    const bool Bank=D->Run.TrialId==TEXT("Bank");
    if(Action==TEXT("clock")){H->bAdminFreezeClock=!H->bAdminFreezeClock;Done(H->bAdminFreezeClock?TEXT("Таймер ограбления остановлен."):TEXT("Таймер ограбления продолжен."));return;}
    if(Action==TEXT("time")){H->State.PoliceAt=FMath::Max(H->State.Elapsed,H->State.PoliceAt+FMath::Clamp(Value,-600,600));Done(TEXT("Срок полиции изменён."));return;}
    if(Action==TEXT("police")){H->SpawnPolice();Done(TEXT("Подкрепление вызвано."));return;}
    if(Action==TEXT("alarm") && Bank){H->Alarm(Own);Done(TEXT("Тревога включена."));return;}
    if(Action==TEXT("vault") && Bank){H->State.Vault=H->Vault=true;H->State.Breached=H->Breached=Argument==TEXT("breach");H->GrantCash();Done(TEXT("Хранилище открыто, купюры созданы один раз."));return;}
    if(Action==TEXT("cordon") && Bank){H->Alarm(Own);H->State.PoliceAt=H->State.Elapsed;Done(TEXT("Оцепление включается. Вывоз будет заблокирован."));return;}
    if(Action==TEXT("train_stop") && !Bank){H->State.TrainMissed=false;H->State.TrainStopping=H->State.TrainStopped=true;H->State.PoliceAt=H->State.Elapsed+D->Definition->PoliceDelay;H->TrainX=33000;H->SpawnNPCs();Done(TEXT("Состав остановлен у переезда."));return;}
    if(Action==TEXT("train_hint") && !Bank){Done(FString::Printf(TEXT("Тестовая подсказка: ящик %03d."),H->State.WinningBox+1));return;}
    Fail(TEXT("Действие не подходит для текущей локации."));
}
