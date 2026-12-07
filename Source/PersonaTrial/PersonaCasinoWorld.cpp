#include "PersonaCasinoTables.h"
#include "PersonaCharacter.h"
#include "PersonaProgression.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "GameFramework/GameStateBase.h"

void UPersonaInteraction::ServerTableGrip_Implementation(APersonaCasinoTable* Table,APersonaCasinoPiece* Piece,FVector_NetQuantize Point,int32 Amount,int64 Epoch)
{
    auto C=Cast<APersonaCharacter>(GetOwner());if(!C || !Table || C->CasinoTable!=Table || !C->IsAlive())return;
    auto P=Table->Record.Players.FindByPredicate([&](const auto& Entry){return Entry.Id==C->PersistentId;});if(!P || Epoch<=P->LastRequest || Epoch<C->CasinoGripSequence)return;
    if(!Piece){C->CasinoGripPiece=nullptr;C->ForceNetUpdate();return;}
    if(Piece->Table!=Table || Piece->Seat!=C->CasinoSeat || Point.ContainsNaN() || FVector::Dist(Point,C->GetMesh()->GetSocketLocation(TEXT("upperarm_r")))>65)return;
    const bool Card=Piece->PieceRole==TEXT("Card"),Money=Piece->PieceRole==TEXT("Pocket") || Piece->PieceRole==TEXT("Bankroll");if(!Card && !Money && Piece->PieceRole!=TEXT("DiceCup"))return;
    C->CasinoGripSequence=Epoch;C->CasinoGripPiece=Piece;C->CasinoGripTarget=Point;C->CasinoGripAmount=FMath::Clamp(Amount,0,Piece->Amount);C->ForceNetUpdate();
}

FRotator APersonaCasinoTable::Facing(int32 Seat){return FRotator(0,Seat==2?90:Seat==3?-90:Seat==4?180:0,0);}
FVector APersonaCasinoTable::RackPoint(int32 Seat)
{const FVector P[]={FVector(-120,45,83.2f),FVector(120,45,83.2f),FVector(-135,-38,83.2f),FVector(135,-38,83.2f),FVector(110,-45,83.2f)};return P[FMath::Clamp(Seat,0,4)];}
FVector APersonaCasinoTable::WagerPoint(int32 Seat)
{const FVector P[]={FVector(-70,6,82.2f),FVector(70,6,82.2f),FVector(-95,-24,82.2f),FVector(95,-24,82.2f),FVector(70,-24,82.2f)};return P[FMath::Clamp(Seat,0,4)];}
FVector APersonaCasinoTable::CardPoint(int32 Seat)
{const FVector P[]={FVector(-85,35,82.2f),FVector(85,35,82.2f),FVector(-125,-5,82.2f),FVector(125,-5,82.2f),FVector(100,-55,82.2f)};return P[FMath::Clamp(Seat,0,4)];}
void UPersonaInteraction::ServerTableDrop_Implementation(APersonaCasinoTable* Table,const FString& Hand,int32 Revision,int64 Request,FName PieceKind,int32 Value,int32 Amount,FVector_NetQuantize Point)
{auto C=Cast<APersonaCharacter>(GetOwner());if(C && Table && C->CasinoTable==Table)Table->Drop(C,Hand,Revision,Request,PieceKind,Value,Amount,Point);}
void APersonaCasinoTable::Drop(APersonaCharacter* C,const FString& Hand,int32 InRevision,int64 RequestId,FName PieceKind,int32 Value,int32 Amount,FVector Point)
{
    auto P=C?Player(C->PersistentId):nullptr;if(!HasAuthority() || !P || C->CasinoTable!=this || !C->IsAlive() || C->bTransit)return;
    if(RequestId<=P->LastRequest){SendView(C);return;}
    if(C->CasinoGripSequence==RequestId){if(auto Held=C->CasinoGripPiece.Get();Held && Held->Table==this){Held->Start=GetActorTransform().InverseTransformPosition(C->CasinoGripTarget);Held->Started=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();Held->ForceNetUpdate();}C->CasinoGripPiece=nullptr;C->ForceNetUpdate();}
    if(Point.ContainsNaN() || FMath::Abs(Point.Z-82.2f)>4 || FVector::DistSquared(C->GetActorLocation(),GetActorTransform().TransformPosition(Seats[C->CasinoSeat]))>FMath::Square(30.f)){P->LastRequest=RequestId;SendView(C,TEXT("Положите предмет обратно"));return;}
    const bool ParallelLobby=Record.Phase==0 && !P->Ready && PieceKind==TEXT("Pocket") && InRevision>=Record.Revision-8 && InRevision<=Record.Revision;
    if(Hand!=Record.Round || (InRevision!=Record.Revision && !ParallelLobby)){P->LastRequest=RequestId;SendView(C,TEXT("Ход уже изменился"));return;}
    const FVector Offset=Facing(P->Seat).UnrotateVector(Point-WagerPoint(P->Seat)),RackOffset=Facing(P->Seat).UnrotateVector(Point-RackPoint(P->Seat));const bool InBet=FVector::Dist2D(Point,WagerPoint(P->Seat))<28 && Offset.Y<15;const bool InRack=FMath::Abs(RackOffset.X)<12 && FMath::Abs(RackOffset.Y)<5;const bool InMuck=FVector::Dist2D(Point,FVector(0,-62,82.2f))<32;
    if(PieceKind==TEXT("Pocket") && IsPoker() && Record.Phase==0 && InRack && Amount>0 && Amount<=CountChips(C))
    {Request(C,Hand,InRevision,RequestId,TEXT("buyin"),Amount);MulticastGesture(C,TEXT("PlayerReach"));return;}
    if(PieceKind==TEXT("Bankroll") && IsPoker() && Record.Phase==2 && Record.Players.IsValidIndex(Record.Turn) && Record.Players[Record.Turn].Id==P->Id && InBet)
    {
        const int32 Due=FMath::Max(0,Record.CurrentBet-P->Contribution);
        if(Amount>0 && Amount<=P->Reserved && (Amount>=Due || Amount==P->Reserved)){Request(C,Hand,InRevision,RequestId,Amount<=Due?TEXT("call"):TEXT("raise"),P->Contribution+Amount);MulticastGesture(C,TEXT("PlayerReach"));return;}
    }
    if(PieceKind==TEXT("Card") && InMuck && P->Cards.IsValidIndex(Value))
    {if(Record.Phase==5 && Record.Game==TEXT("draw"))Request(C,Hand,InRevision,RequestId,TEXT("Card"),Value);else if(Record.Phase==2)Request(C,Hand,InRevision,RequestId,TEXT("fold"),0);else {P->LastRequest=RequestId;SendView(C);}MulticastGesture(C,TEXT("PlayerReach"));return;}
    if(PieceKind==TEXT("Card") && Record.Phase==5 && Record.Game==TEXT("draw") && P->Cards.IsValidIndex(Value) && (P->Selection&(1<<Value)) && FVector::Dist2D(Point,CardPoint(P->Seat))<35){Request(C,Hand,InRevision,RequestId,TEXT("Card"),Value);MulticastGesture(C,TEXT("PlayerReach"));return;}
    if(PieceKind==TEXT("Pocket") && !IsPoker() && Record.Game!=TEXT("roulette") && Record.Phase==0 && InBet && Amount==10)
    {Request(C,Hand,InRevision,RequestId,TEXT("ready"),0);MulticastGesture(C,TEXT("PlayerReach"));return;}
    if(PieceKind==TEXT("DiceCup") && Record.Game==TEXT("dice") && Record.Phase==2 && FVector::Dist2D(Point,FVector::ZeroVector)<80){Request(C,Hand,InRevision,RequestId,TEXT("roll"),0);return;}
    if(PieceKind==TEXT("Pocket") && Record.Game==TEXT("roulette") && Record.Phase==0 && Amount==10)
    {
        const float X=Point.X-30,Y=Point.Y;int32 Choice=-1;
        if(Y>=-15 && Y<=15 && X>=-50 && X<=46){if(X<-43.45f)Choice=0;else {const int32 Column=FMath::RoundToInt((X+40)/6.9f),Row=FMath::RoundToInt((10-Y)/10.f);if(Column>=0 && Column<12 && Row>=0 && Row<3)Choice=Column*3+Row+1;}}
        else if(Y>15 && Y<25){const int32 Column=FMath::RoundToInt((X+30)/19.f);if(Column>=0 && Column<4)Choice=37+Column;}
        if(Choice>=0 && CountChips(C)>=10){P->BetChoice=Choice;Request(C,Hand,InRevision,RequestId,TEXT("ready"),0);MulticastGesture(C,TEXT("PlayerReach"));return;}
    }
    P->LastRequest=RequestId;SendView(C,PieceKind==TEXT("Card") || PieceKind==TEXT("cancel")?FString():TEXT("Верните фишки или перенесите за линию ставки"));
}
void APersonaCasinoTable::MulticastGesture_Implementation(APersonaCharacter* C,FName Clip)
{
    if(!C || C->CasinoTable!=this)return;C->CasinoGesture=Clip;C->CasinoGestureUntil=GetWorld()->GetTimeSeconds()+1.35f;
}
void APersonaCasinoTable::SyncTableObjects()
{
    if(!HasAuthority())return;TSet<APersonaCasinoPiece*> Keep;
    auto Object=[&](FName PieceKind,int32 Seat,const FVector& Point,int32 Amount=0,int32 Value=0)
    {
        auto Found=Pieces.FindByPredicate([&](auto A){return IsValid(A) && A->PieceRole==PieceKind && A->Seat==Seat && A->Value==Value;});auto A=Found?Found->Get():Piece(PieceKind,Seat,Value,Point);if(!A)return;
        if(A->Amount!=Amount){if(PieceKind==TEXT("Wager")){A->Start=RackPoint(Seat);A->Started=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();}else if(PieceKind==TEXT("Pot")){A->Start=WagerPoint(Record.Players.IsValidIndex(Record.Turn)?Record.Players[Record.Turn].Seat:0);A->Started=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();}}
        A->SetActorRelativeLocation(Point);A->Amount=Amount;Keep.Add(A);A->ForceNetUpdate();
    };
    Object(TEXT("Muck"),-1,FVector(0,-62,82.2f));
    if(Kind==TEXT("Roulette"))Object(TEXT("RouletteLayout"),-1,FVector(30,0,82.15f));
    if(Record.Button>=0)Object(TEXT("DealerButton"),Record.Button,CardPoint(Record.Button)+Facing(Record.Button).RotateVector(FVector(26,-8,0)));
    if((Record.Phase==2 || Record.Phase==5) && Record.Players.IsValidIndex(Record.Turn)){const int32 Seat=Record.Players[Record.Turn].Seat;Object(TEXT("TurnMarker"),Seat,WagerPoint(Seat)+Facing(Seat).RotateVector(FVector(0,12,0)));}
    const float Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();const bool Paying=Record.Phase==4 && Now<Deadline-6.5f;
    const auto Payouts=Paying && IsPoker()?PokerPayouts(Record):TArray<int32>();
    for(int32 PlayerIndex=0;PlayerIndex<Record.Players.Num();++PlayerIndex)
    {
        const auto& P=Record.Players[PlayerIndex];
        const FVector Rack=RackPoint(P.Seat);const auto Rotation=Facing(P.Seat);
        if(P.Seated && !P.Bot)if(auto C=Character(P.Id);C && C->CasinoTable==this)
        {
            const FVector Pockets[]={FVector(-138,33,83.2f),FVector(138,33,83.2f),FVector(-147,-20,83.2f),FVector(147,-20,83.2f)};const FVector Pocket=Pockets[FMath::Clamp(P.Seat,0,3)];
            Object(TEXT("Pocket"),P.Seat,Pocket,CountChips(C));
            Object(TEXT("InventoryTray"),P.Seat,Pocket-FVector(0,0,.8f));
            Object(TEXT("PlayingRack"),P.Seat,Rack-FVector(0,0,.8f));
            Object(TEXT("BetLine"),P.Seat,WagerPoint(P.Seat)+Rotation.RotateVector(FVector(0,15,-.15f)));
            if(Kind==TEXT("Blackjack") && Record.Phase==2)Object(TEXT("Hand"),P.Seat,GetActorTransform().InverseTransformPosition(C->GetMesh()->GetSocketLocation(TEXT("hand_r"))));
        

        }
        const int32 Payout=Payouts.IsValidIndex(PlayerIndex)?Payouts[PlayerIndex]:Paying && !IsPoker()?P.LastPayout:0;
        if(IsPoker() && P.Reserved-Payout>0)Object(TEXT("Bankroll"),P.Seat,Rack,P.Reserved-Payout);
        if(Paying && Payout>0)Object(TEXT("Payout"),P.Seat,FMath::Lerp(FVector(0,-30,82.2f),Rack,FMath::SmoothStep(0.f,1.f,FMath::Clamp((Now-(Deadline-8))/1.5f,0.f,1.f))),Payout);
        if(P.InRound && P.Spent>0 && !Record.Settled){FVector BetAt=WagerPoint(P.Seat);if(Record.Game==TEXT("roulette")){const int32 Choice=P.BetChoice;BetAt=Choice==0?FVector(-17,0,82.2f):Choice<=36?FVector(30-40+(Choice-1)/3*6.9f,10-(Choice-1)%3*10,82.2f):FVector(30-30+(Choice-37)*19,19,82.2f);BetAt.Z+=P.Seat*.35f;}Object(TEXT("Wager"),P.Seat,BetAt,IsPoker()?P.Contribution:P.Spent);}
    }
    if(Record.Pot>0 && !Record.Settled)
    {
        int32 OnLines=0;for(const auto& P:Record.Players)if(P.InRound)OnLines+=P.Contribution;
        if(Record.Pot>OnLines)Object(TEXT("Pot"),-1,FVector(0,-30,82.2f),Record.Pot-OnLines);
    }
    if(Kind==TEXT("Russian") && Record.Phase>0)Object(TEXT("DuelGun"),-1,FVector(0,-45,83.5f));
    const TSet<FName> Roles={TEXT("Muck"),TEXT("ModeHoldem"),TEXT("ModeDraw"),TEXT("InventoryTray"),TEXT("PlayingRack"),TEXT("Bankroll"),TEXT("Pocket"),TEXT("Wager"),TEXT("Pot"),TEXT("Payout"),TEXT("TurnMarker"),TEXT("BetLine"),TEXT("Hand"),TEXT("DiceCup"),TEXT("DuelGun"),TEXT("DealerButton"),TEXT("RouletteLayout")};
    for(int32 I=Pieces.Num()-1;I>=0;--I)if(IsValid(Pieces[I]) && Roles.Contains(Pieces[I]->PieceRole) && !Keep.Contains(Pieces[I])){Pieces[I]->Destroy();Pieces.RemoveAt(I);}
}
