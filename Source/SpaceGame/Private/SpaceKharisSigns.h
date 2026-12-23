#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

/** Which signs Mos Karris shows: tiles and trade marks, the lettered set, or the old boards. */
namespace SpaceKharisSigns
{
	inline bool Letters() { return FParse::Param(FCommandLine::Get(), TEXT("KharisType")); }
	inline bool Quiet() { return !Letters() && FParse::Param(FCommandLine::Get(), TEXT("KharisQuiet")); }
}
