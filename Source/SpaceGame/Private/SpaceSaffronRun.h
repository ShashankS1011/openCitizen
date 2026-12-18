#pragma once

#include "CoreMinimal.h"
#include "SpaceSaffronClock.h"

class ASpaceCharacter;
class ASpaceSite;
class ASpaceShip;
class UTextRenderComponent;

class FSpaceSaffronRun
{
public:
	static TSharedPtr<FSpaceSaffronRun> Open(ASpaceSite& Site);
	void Shutdown();
	void Cancel();
	void Tick(const ASpaceSite& Site);
	FString Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool Request(const ASpaceSite& Site, ASpaceCharacter& By);
	const SpaceSaffron::FClock& Progress() const { return Clock; }

private:
	void Boards();
	bool Eligible(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	bool SamePilot(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	int32 Card(const ASpaceSite& Site, const ASpaceCharacter& By) const;
	SpaceSaffron::FClock Clock;
	TWeakObjectPtr<ASpaceCharacter> Runner;
	TWeakObjectPtr<ASpaceShip> Ship;
	bool bHadShip = false;
	TWeakObjectPtr<UTextRenderComponent> Clocks[4];
	FString LastText[4];
};

