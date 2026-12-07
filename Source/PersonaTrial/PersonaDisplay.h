#pragma once
#include "CoreMinimal.h"

// Persistence keys stay untouched; generated account suffixes are not nicknames.
inline FString PersonaDisplayName(const FString& Original)
{
    FString Name=Original;int32 At=INDEX_NONE;
    if(Name.FindLastChar(TEXT('-'),At))
    {
        const FString Tail=Name.Mid(At+1);bool Identifier=Tail.Len()>=8;
        for(TCHAR C:Tail)Identifier&=FChar::IsHexDigit(C);
        if(Identifier)Name=Name.Left(At);
    }
    Name=Name.TrimStartAndEnd().Left(24);return Name.IsEmpty()?FString(TEXT("Участник")):Name;
}
