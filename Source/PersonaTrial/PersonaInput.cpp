#include "PersonaInput.h"
#include "PersonaCasinoTables.h"
#include "PersonaProgression.h"
#include "PersonaFramework.h"
#include "PersonaCharacter.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"

namespace
{
bool AdminKey(const FKeyEvent& E)
{
    // Windows VK_OEM_3 is unchanged by EN/RU layout; Tilde covers other hosts.
    return E.GetKey()==EKeys::Tilde || E.GetKey()==EKeys::F10 || E.GetKeyCode()==0xC0
        || E.GetCharacter()==TEXT('`') || E.GetCharacter()==0x451 || E.GetCharacter()==0x401;
}
APersonaPlayerController* LocalController()
{
    auto W=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
    if(W) if(auto PC=Cast<APersonaPlayerController>(W->GetFirstPlayerController());PC && PC->IsLocalController()) return PC;
    if(GEngine) for(const auto& Context:GEngine->GetWorldContexts())
        if(auto World=Context.World();World && World->IsGameWorld())
            if(auto PC=Cast<APersonaPlayerController>(World->GetFirstPlayerController());PC && PC->IsLocalController()) return PC;
    return nullptr;
}
}
bool FPersonaInput::HandleKeyDownEvent(FSlateApplication&,const FKeyEvent& E)
{
    auto PC=LocalController(); if(!PC || !PC->IsLocalController()) return false;
    if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && (C->CasinoTable || C->CasinoCashier) && E.GetKey()==EKeys::SpaceBar)
    {C->StopJumping();return true;}
    if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->CasinoTable && E.GetKey()==EKeys::Tab)return true;
    if(E.GetKey()==EKeys::LeftShift || E.GetKey()==EKeys::RightShift)if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->CasinoTable && C->Interaction->CasinoPanel && !PC->IsPauseOpen()){if(!E.IsRepeat())C->Interaction->CasinoPanel->SetTableLook(true);return true;}
    if(E.GetKey()==EKeys::Escape && !PC->IsPauseOpen())if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->CasinoTable && C->Interaction->CasinoPanel){if(!E.IsRepeat() && !C->Interaction->CasinoPanel->SessionBack())PC->TogglePauseMenu();return true;}
    if(E.GetKey()==EKeys::Q && !PC->IsPanelOpen() && !PC->IsPauseOpen())if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->Vehicle){C->GearMouseStart();return true;}
    if(AdminKey(E) && PC->IsHost())
    {
        if(!E.IsRepeat()) PC->TogglePanel();
        bAdminDown=true; return true;
    }
    if(E.GetKey()==EKeys::Tab && !PC->IsPanelOpen() && !PC->IsPauseOpen())
    { if(!E.IsRepeat()) PC->HandleTab(); return true; }
    return false;
}
bool FPersonaInput::HandleKeyUpEvent(FSlateApplication&,const FKeyEvent& E)
{
    if(E.GetKey()==EKeys::Q)if(auto PC=LocalController())if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->bGearMouseHeld){C->GearMouseEnd();return true;}
    if(E.GetKey()==EKeys::LeftShift || E.GetKey()==EKeys::RightShift)if(auto PC=LocalController())if(auto C=Cast<APersonaCharacter>(PC->GetPawn());C && C->CasinoTable && C->Interaction->CasinoPanel){C->Interaction->CasinoPanel->SetTableLook(false);return true;}
    if(!AdminKey(E)) return false;
    const bool Consumed=bAdminDown; bAdminDown=false; return Consumed;
}

bool FPersonaInput::HandleMouseMoveEvent(FSlateApplication&,const FPointerEvent& E)
{
    auto PC=LocalController();auto C=PC?Cast<APersonaCharacter>(PC->GetPawn()):nullptr;auto P=C?C->Interaction->CasinoPanel.Get():nullptr;if(!P || !P->TableMode || !P->TableLook)return false;
    auto R=PC->GetControlRotation();R.Yaw+=E.GetCursorDelta().X*.12f;R.Pitch=FMath::ClampAngle(R.Pitch-E.GetCursorDelta().Y*.12f,-70,40);PC->SetControlRotation(R);return true;
}

bool FPersonaInput::HandleMouseButtonDownEvent(FSlateApplication&,const FPointerEvent& E){auto PC=LocalController();auto C=PC?Cast<APersonaCharacter>(PC->GetPawn()):nullptr;auto P=C?C->Interaction->CasinoPanel.Get():nullptr;if(P && P->TableLook && C->CasinoTable && C->CasinoTable->Game==TEXT("russian") && C->CasinoTable->DuelStage==2 && E.GetEffectingButton()==EKeys::LeftMouseButton && !PC->IsPauseOpen()){P->TryDuelFire();return true;}return false;}
