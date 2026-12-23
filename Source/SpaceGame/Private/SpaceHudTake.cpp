#include "SpaceHudTake.h"

#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

void FSpaceHudTake::Step(const int32 Id, ASpaceGameMode& Game, ASpaceCharacter& Walker, ASpaceNpc* Person, const FString& ShotDir, const double Time, const double Dt)
{
	ASpaceCharacter::FCommands Cmd;
	const FVector Eye = Walker.InteractionHeadCm(), Up = Walker.GetActorUpVector();
	const bool bThird = Id == Field;
	bGentle = Id == Hold || (Id == Cabin && !Person);
	if (Time <= 0.)
	{
		// -HudTake4K: the same pictures on the largest screen people have.
		static const bool bLarge = FParse::Param(FCommandLine::Get(), TEXT("HudTake4K"));
		if (bLarge && GEngine) { GEngine->Exec(Walker.GetWorld(), TEXT("r.SetRes 3840x2160w")); }
		Walker.Heal(100.);
		Cmd.Select = 0;
		Walker.Script = Cmd;
		return;
	}
	const auto Do = [this](const int32 Number) { if (Deed != Number-1) { return false; } Deed = Number; return true; };
	// Looks to one side at first, then at the person, and level again once the gun is out.
	const bool bLook = Person && Time > 1.5 && Time < 6.4;
	if (bLook)
	{
		const FVector To = (Person->TalkPoint()-Eye).GetSafeNormal();
		const FVector Flat = FVector::VectorPlaneProject(To, Up).GetSafeNormal(), Ahead = FVector::VectorPlaneProject(Walker.LookDirection(), Up).GetSafeNormal();
		const double Off = FMath::Atan2((Ahead^Flat)|Up, Ahead|Flat);
		Cmd.YawRad = Off*FMath::Min(1., Dt*7.);
		Cmd.PitchRad = (FMath::Asin(FMath::Clamp(To|Up, -1., 1.))-Walker.LookPitchRad())*FMath::Min(1., Dt*7.);
	}
	else if (Person && Time <= 1.5) { Cmd.YawRad = Time < .4 ? 1.5*Dt : 0.; }
	else
	{
		Cmd.PitchRad = (-.02-Walker.LookPitchRad())*FMath::Min(1., Dt*5.);
		// (Away from them before anything is fired, or the whole port joins in.)
		if (Person && Time > 6.4 && Time < 8.6) { Cmd.YawRad = .9*Dt; }
	}
	bPrompt |= !Walker.FocusPrompt().IsEmpty();
	if (Time > 3.9 && Do(1))
	{
		Walker.Hear(Person ? Person->Name() : FString(TEXT("Tomas Rell")), TEXT("The lower gate shuts at dusk. If you want the noodles, go now, and tell them I sent you."));
	}
	if (Time > 6.6) { Cmd.Select = Time < 7.6 ? 1 : 2; }
	if (Time > 9. && Time < 14.2)
	{
		Cmd.bAim = Time > 9.5;
		// (Not aboard: it burns, and those outside shoot back.)
		Cmd.bFire = !bGentle && Time > 9.95 && Walker.RoundsLeft() > (Time < 12.1 ? 4 : 0) && (Time > 12.1 || FMath::Fmod(Time, .9) < (Time < 10.8 ? .7 : .84));
		if (Time > 13.4 && Walker.RoundsLeft() <= 0) { Cmd.bAim = false; }
	}
	if (Time > 9.88 && !bSighted && !bThird)
	{
		// Where the middle of the sight's window is on the screen when the gun is still: it ought to be the middle of the screen.
		bSighted = true;
		const UCameraComponent* Lens = Walker.FindComponentByClass<UCameraComponent>();
		TInlineComponentArray<UStaticMeshComponent*> Parts(&Walker);
		for (const UStaticMeshComponent* Part : Parts)
		{
			if (!Lens || !Part->IsVisible() || !Part->GetStaticMesh() || !Part->GetStaticMesh()->GetName().Contains(TEXT("rifle"))) { continue; }
			const FVector At = Lens->GetComponentTransform().InverseTransformPosition(Part->GetComponentTransform().TransformPosition(FVector(8.5, 0., 15.6)));
			UE_LOG(LogTemp, Display, TEXT("[hud] #%d sight window from the eye: ahead %.2f right %.2f up %.2f cm"), Id, At.X, At.Y, At.Z);
		}
	}
	Least = FMath::Min(Least, Walker.RoundsLeft());
	if (Time > 10.6 && Do(2)) { Walker.TakeHit(34., Eye, Person ? static_cast<AActor*>(Person) : static_cast<AActor*>(Game.PlayerShip())); }
	if (Time > 11.7 && Do(3)) { Walker.TakeHit(44., Eye, Person ? static_cast<AActor*>(Person) : static_cast<AActor*>(Game.PlayerShip())); }
	if (Time > 9. && Deed < 3 && Walker.HealthShare() < (Deed < 2 ? .98 : .6)) { Walker.Heal(Deed < 2 ? 100. : 10.); }
	if (Time > 14.6 && Do(4))
	{
		Game.Books().Pay(250);
		if (const int32 Pack = SpaceItems::Find(TEXT("charge_pack")); Pack >= 0) { Game.Pack().Add(Pack, 2); }
		Cmd.bReload = true;
	}
	if (bThird && Time > 1. && Time < 3.) { Cmd.Forward = 1.; }
	Walker.Script = Cmd;

	static const double At[] = {1.2, 3.4, 4.8, 7.2, 8.4, 10., 10.75, 12.05, 14.3, 15.4};
	if (Still < UE_ARRAY_COUNT(At) && Time > At[Still] && !FScreenshotRequest::IsScreenshotRequested())
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("hud_%d_%d.png"), Id, Still), true, false);
		++Still;
	}
}

bool FSpaceHudTake::Finish(const int32 Id, FString& Note)
{
	Note += FString::Printf(TEXT(" stills %d, deeds %d, prompt seen %d, fewest rounds %d"), Still, Deed, bPrompt, Least);
	const bool bPassed = Still == 10 && Deed == 4 && (Least == 0 || bGentle);
	UE_LOG(LogTemp, Display, TEXT("[hud] #%d passed=%d%s"), Id, bPassed, *Note);
	return bPassed;
}
