#include "SpaceHUD.h"
#include "SpaceFootHud.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "SpaceCharacter.h"
#include "Engine/Texture2D.h"
#include "PlanetUnreal.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"
#include "SpaceBattle.h"
#include "SpaceSite.h"
#include "SpaceBike.h"
#include "SpaceInstruments.h"
#include "SpacePaint.h"
#include "SpaceRainHouse.h"
#include "SpaceArcades.h"
#include "SpaceStreetLife.h"
#include "SpaceUi.h"
#include "SpaceHudArt.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/TextureRenderTarget2D.h"

void ASpaceHUD::DrawHUD()
{
	Super::DrawHUD();
	DrawPawn();
	// Over whatever the pawn's own instruments are: the pilot's money and hold, news, and the menu.
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || !Canvas)
	{
		return;
	}
	using namespace SpaceUi;
	const float Unit = Canvas->ClipY / 1080.f;
	const float W = Canvas->ClipX / Unit;
	const FSpacePaint Paint(Canvas, Unit);
	const ASpaceShip* Flown = Cast<ASpaceShip>(GetOwningPawn());
	// Leave the panoramic windscreen clear to the edges. The wallet
	// stays available in external view and on foot.
	const bool bHideWallet = Flown && (Flown->IsMapOpen() || !Flown->ShowsFlightHints() ||
		(Flown->HasWyvernFaceplate() && !Flown->IsThirdPersonCamera()) ||
		Flown->IsInspectingDash() || Flown->IsLookingAft() || Flown->LookingAtCanopy());
	const bool bPrior = SpaceFootHud::Prior();
	if (!bPrior && !Game->Menu().IsOpen() && !(Flown && Flown->IsMapOpen())) { SpaceFootHud::DrawPurse(Paint, W, *Game); }
	if (bPrior && !bHideWallet && !Game->Menu().IsOpen())
	{
		// Money and the hold, each in a small box of its own, top right.
		TArray<FString> Chips;
		Game->BooksStatus().ParseIntoArray(Chips, TEXT("    "));
		float X = W - 30.f;
		for (int32 Index = Chips.Num() - 1; Index >= 0; --Index)
		{
			const FString Words = Chips[Index].TrimStartAndEnd();
			const float Wide = Paint.Measure(Words, 19.f, FSpacePaint::Mono) + 24.f;
			X -= Wide;
			Paint.Rect(X, 20.f, Wide, 32.f, FLinearColor(0.f, 0.01f, 0.015f, 0.45f));
			Paint.Rect(X, 20.f, 2.f, 32.f, Fade(Amber, 0.8f));
			Paint.Text(Words, X + 13.f, 25.f, 19.f, Fade(Amber, 0.9f), FSpacePaint::Left, FSpacePaint::Mono);
			X -= 8.f;
		}
	}
	if (!(Flown && Flown->IsMapOpen()) && !Game->Menu().IsOpen())
	{
		// Something happening aboard. (The crew say so out loud, the ship's own screens show it, and nothing is written over the view.)
		const FString Aboard = bPrior ? Game->AboardStatus() : FString();
		if (!Aboard.IsEmpty())
		{
			const float Wide = Paint.Measure(Aboard, 17.f, FSpacePaint::Bold) + 40.f;
			const float X = W * 0.5f - Wide * 0.5f;
			const FLinearColor Alarm(1.f, 0.3f, 0.24f, 0.95f);
			Paint.Rect(X, 70.f, Wide, 32.f, FLinearColor(0.06f, 0.f, 0.f, 0.6f));
			Paint.Rect(X, 70.f, 3.f, 32.f, Alarm);
			Paint.Rect(X + Wide - 3.f, 70.f, 3.f, 32.f, Alarm);
			Paint.Text(Aboard, W * 0.5f, 76.f, 17.f, Alarm, FSpacePaint::Centre, FSpacePaint::Bold);
		}
	}
	if (Game->BannerFresh() > 0.0)
	{
		// News: a dark band with a bright edge, in the middle near the top.
		const float Fresh = static_cast<float>(Game->BannerFresh());
		const float Wide = Paint.Measure(Game->Banner(), 25.f, FSpacePaint::Bold, 40) + 76.f;
		const float X = W * 0.5f - Wide * 0.5f;
		Gradient(Paint, X, 116.f, Wide, 46.f, FLinearColor(0.f, 0.015f, 0.022f, 0.78f * Fresh), FLinearColor(0.f, 0.008f, 0.012f, 0.6f * Fresh));
		Paint.Rect(X, 116.f, 4.f, 46.f, Fade(Amber, Fresh));
		Paint.Rect(X + Wide - 4.f, 116.f, 4.f, 46.f, Fade(Amber, Fresh));
		Paint.Rect(X, 161.f, Wide, 1.f, Fade(Amber, 0.5f * Fresh));
		Paint.Text(Game->Banner(), W * 0.5f, 125.f, 25.f, Fade(Amber, Fresh), FSpacePaint::Centre, FSpacePaint::Bold, 40);
	}
	if (Flown && !Game->Menu().IsOpen()) { Game->DrawFlightCamera(Paint, W); }
	if (Flown && !Flown->IsMapOpen()) { Game->DrawHeardAtHelm(Paint, W); }
	Game->SoftenBehindMenu();
	Game->Menu().Draw(Paint, W, 1080.f);
}

void ASpaceGameMode::SoftenBehindMenu() const
{
	if (!ExposureVolume) { return; }
	FPostProcessSettings& Look = ExposureVolume->Settings;
	// (A conversation has a lens of its own.)
	const bool bWanted = (MenuStack.IsOpen() && MenuStack.Page().SpokenLine.IsEmpty()) || (Ship && Ship->IsMapOpen());
	static double Since = 0.0;
	if (!bWanted)
	{
		if (Since > 0.0)
		{
			Since = 0.0;
			Look.bOverride_DepthOfFieldEnabled = Look.bOverride_DepthOfFieldFocalDistance = Look.bOverride_DepthOfFieldSensorWidth =
				Look.bOverride_DepthOfFieldFstop = Look.bOverride_DepthOfFieldMinFstop = false;
		}
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if (Since <= 0.0) { Since = Now; }
	// A lens wide open and focused a hand's breadth away: everything there is to see lies behind that.
	const float In = FMath::SmoothStep(0.f, 1.f, static_cast<float>((Now-Since)/.22));
	Look.bOverride_DepthOfFieldEnabled = true;
	Look.DepthOfFieldEnabled = true;
	Look.bOverride_DepthOfFieldFocalDistance = true;
	Look.DepthOfFieldFocalDistance = 24.f;
	Look.bOverride_DepthOfFieldSensorWidth = true;
	Look.DepthOfFieldSensorWidth = 36.f;
	Look.bOverride_DepthOfFieldFstop = true;
	Look.DepthOfFieldFstop = FMath::Exp(FMath::Lerp(FMath::Loge(28.f), FMath::Loge(1.4f), In));
	Look.bOverride_DepthOfFieldMinFstop = true;
	Look.DepthOfFieldMinFstop = 1.2f;
}

void ASpaceHUD::DrawPawn()
{
	if (const ASpaceShip* Ship = Cast<ASpaceShip>(GetOwningPawn()))
	{
		// Under a page of the menu the flight readings would only show through the words. (A call keeps them: one flies on.)
		const ASpaceGameMode* Over = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		const bool bPage = Over && Over->Menu().IsOpen() && Over->Menu().Page().SpokenLine.IsEmpty();
		if (Canvas && !bPage)
		{
			DrawShip(*Ship);
		}
		return;
	}
	using namespace SpaceUi;
	if (const ASpaceBike* Bike = Cast<ASpaceBike>(GetOwningPawn()))
	{
		if (Canvas && !SpaceFootHud::Prior())
		{
			const float Unit = Canvas->ClipY / 1080.f;
			SpaceFootHud::DrawBike(FSpacePaint(Canvas, Unit), Canvas->ClipX / Unit, *Bike);
		}
		else if (Canvas)
		{
			// The bike has one instrument: its speed.
			const float Unit = Canvas->ClipY / 1080.f;
			const float W = Canvas->ClipX / Unit;
			const FSpacePaint Paint(Canvas, Unit);
			Paint.Text(FString::Printf(TEXT("%.0f"), Bike->SpeedMps() * 3.6), W * 0.5f, 952.f, 54.f, Glass, FSpacePaint::Centre, FSpacePaint::Light);
			Label(Paint, TEXT("km/h"), W * 0.5f, 1012.f, 15.f, GlassDim, FSpacePaint::Centre);
			float X = 36.f;
			X += Key(Paint, TEXT("F"), TEXT("get off"), X, 1020.f, 0.8f) + 26.f;
			X += Key(Paint, TEXT("V"), TEXT("view"), X, 1020.f, 0.8f) + 26.f;
			Key(Paint, TEXT("Shift"), TEXT("boost"), X, 1020.f, 0.8f);
		}
		return;
	}
	const ASpaceCharacter* Character = Cast<ASpaceCharacter>(GetOwningPawn());
	if (!Character || !Canvas)
	{
		return;
	}
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (Game && Game->Menu().IsOpen())
	{
		return;
	}
	const float Unit = Canvas->ClipY / 1080.f; // everything is laid out for a 1080-line screen and scaled
	const float W = Canvas->ClipX / Unit;
	const float Mid = W * 0.5f;
	const FSpacePaint Paint(Canvas, Unit);

	if (Game)
	{
		Game->DrawLocalGuide(Paint, W);
		Game->DrawStreetTalk(Paint, W);
		FSpaceRainHouse::DrawSlip(*Game,*Character,Paint);
		FSpaceArcades::DrawSlip(*Game,*Character,Paint);
		FSpaceStreetLife::Draw(*Game,*Character,Paint);
	}
	if (Game && PlayerOwner && !SpaceFootHud::Prior())
	{
		SpaceFootHud::Draw(Paint, W, *PlayerOwner, *Character, *Game);
		return;
	}

	// Where shots go. In third person the body is in the way of the exact centre, so it is the same dot.
	if (!Character->IsCarrying())
	{
		const bool bArmed = Character->Held() != ESpaceItem::Hands;
		// Behind the rifle's own sight the mark is the sight's: a ring and a dot in its window, level with the barrel.
		static float Sighted = 0.f;
		const bool bThroughSight = Character->Held() == ESpaceItem::Rifle && Character->IsAiming() && !Character->IsReloading()
			&& Character->ViewBlendAlpha() < .1f;
		Sighted = FMath::FInterpTo(Sighted, bThroughSight ? 1.f : 0.f, GetWorld()->GetDeltaSeconds(), bThroughSight ? 14.f : 22.f);
		if (Sighted > .5f)
		{
			const FLinearColor Lit(1.f, .30f, .06f, FMath::Clamp(2.f*Sighted-1.f, 0.f, 1.f));
			Paint.Arc(Mid, 540.f, 17.f, Fade(Lit, .16f*Lit.A), 5.5f);
			Paint.Arc(Mid, 540.f, 17.f, Fade(Lit, .92f*Lit.A), 1.7f);
			Paint.Disc(Mid, 540.f, 4.6f, Fade(Lit, .20f*Lit.A));
			Paint.Disc(Mid, 540.f, 1.9f, Lit);
			for (int32 Side = 0; Side < 4; ++Side)
			{
				const FVector2D Way(FMath::Cos(UE_HALF_PI*Side), FMath::Sin(UE_HALF_PI*Side));
				Paint.Line(FVector2D(Mid, 540.f)+Way*17.f, FVector2D(Mid, 540.f)+Way*(Side == 1 ? 26.f : 21.f), Fade(Lit, .92f*Lit.A), 1.7f);
			}
		}
		else
		{
			Paint.Disc(Mid, 540.f, 3.4f, FLinearColor(0.f, 0.f, 0.f, 0.45f));
			Paint.Disc(Mid, 540.f, 2.1f, Ink);
		}
		if (bArmed && Sighted <= .5f)
		{
			for (int32 Side = 0; Side < 4; ++Side)
			{
				const float A = UE_HALF_PI * Side;
				const FVector2D Way(FMath::Cos(A), FMath::Sin(A));
				Paint.Line(FVector2D(Mid, 540.f) + Way * 9.f, FVector2D(Mid, 540.f) + Way * 17.f, Fade(Ink, 0.7f), 1.6f);
			}
		}
	}

	// Keep the centre open for a person's face and hands. Controls on
	// machinery stay beside the crosshair so adjacent toggles read clearly.
	const FString Prompt = Character->IsSurveying() ? FString() : Character->FocusPrompt();
	if (!Prompt.IsEmpty() && !Character->Drink().IsSipping())
	{
		const bool bAddressing = Cast<ASpaceNpc>(Character->FocusTarget()) != nullptr;
		const float Top = bAddressing ? (Character->HeardFresh() > 0. ? 926.f : 866.f) : 604.f;
		FString Action = Prompt;
		FString Context;
		int32 Boundary;
		if (bAddressing && Prompt.FindChar(TCHAR(0x00B7), Boundary))
		{
			Action = Prompt.Left(Boundary).TrimEnd();
			Context = Prompt.Mid(Boundary+1).TrimStart();
		}
		const float Gap = Context.IsEmpty() ? 0.f : 39.f + Paint.Measure(Context, 20.f);
		const float ActionWidth = Paint.Measure(Action, 24.f);
		const float Wide = ActionWidth + Gap + 62.f;
		const float X = Mid - Wide * 0.5f;
		Gradient(Paint, X - 13.f, Top, Wide + 26.f, 48.f, FLinearColor(.006f,.021f,.028f,.85f),
			FLinearColor(.002f,.009f,.016f,.74f));
		Paint.Rect(X - 13.f, Top, 3.f, 48.f, Glass);
		Paint.Rect(X, Top+8.f, 34.f, 32.f, Ink);
		Paint.Text(Game && Game->Menu().UsingPad() ? TEXT("A") : TEXT("F"), X + 17.f, Top+11.f, 22.f,
			FLinearColor(0.02f, 0.03f, 0.04f), FSpacePaint::Centre, FSpacePaint::Bold);
		Paint.Text(Action, X + 48.f, Top+9.f, 24.f, Ink);
		if (!Context.IsEmpty())
		{
			Paint.Rect(X + 67.f + ActionWidth, Top+13.f, 1.f, 22.f, Fade(Glass, .5f));
			Paint.Text(Context, X + 87.f + ActionWidth, Top+12.f, 20.f, Glass);
		}
	}

	// Work in hand on the ship's machinery: what, and how sound it is so far.
	const ASpaceShip* Ship = Game ? Game->PlayerShip() : nullptr;
	if (Ship && Ship->IsMending())
	{
		const float Wide = 460.f;
		const float X = Mid - Wide * 0.5f;
		Panel(Paint, X, 676.f, Wide, 84.f, 12.f, Glass);
		Glyph(Paint, TEXT("tool"), X + 18.f, 694.f, 44.f, Glass);
		Label(Paint, TEXT("mending"), X + 78.f, 688.f, 14.f, GlassDim);
		Paint.Text(Ship->MendingWhat(), X + 78.f, 706.f, 23.f, Ink, FSpacePaint::Left, FSpacePaint::Bold);
		Paint.Text(FString::Printf(TEXT("%.0f%%"), Ship->MendingHealth() * 100.0), X + Wide - 18.f, 704.f, 24.f, Health(Ship->MendingHealth()), FSpacePaint::Right, FSpacePaint::Mono);
		Meter(Paint, X + 78.f, 740.f, Wide - 96.f, 6.f, Ship->MendingHealth(), Health(Ship->MendingHealth()), 30);
		if (Game)
		{
			Paint.Text(FString::Printf(TEXT("spares %d   splices %d"), Game->Pack().Count(TEXT("spares")), Game->Pack().Count(TEXT("splice"))), Mid, 768.f, 18.f, Fade(Amber, 0.85f), FSpacePaint::Centre,
				FSpacePaint::Mono);
		}
	}

	// Health, bottom left: always there, bright when hurt; red at the edges of the view for a moment after a hit.
	const double Share = Character->HealthShare();
	const float Sting = static_cast<float>(FMath::Clamp(1.0 - Character->SinceHurt() / 0.6, 0.0, 1.0));
	if (Sting > 0.f)
	{
		const FLinearColor Hurt(0.8f, 0.05f, 0.02f, 0.4f * Sting);
		const FLinearColor Clear(0.8f, 0.05f, 0.02f, 0.f);
		Gradient(Paint, 0.f, 0.f, W, 110.f, Hurt, Clear);
		Gradient(Paint, 0.f, 970.f, W, 110.f, Clear, Hurt);
		Gradient(Paint, 0.f, 0.f, 110.f, 1080.f, Hurt, Clear, true);
		Gradient(Paint, W - 110.f, 0.f, 110.f, 1080.f, Clear, Hurt, true);
	}
	const float Calm = Share < 1.0 ? 1.f : 0.5f;
	Glyph(Paint, TEXT("med"), 36.f, 1006.f, 30.f, Fade(Share < 0.35 ? Red : Ink, Calm));
	Meter(Paint, 78.f, 1017.f, 240.f, 8.f, Share, Fade(Share < 0.35 ? Red : Ink, Calm), 20);
	Paint.Text(FString::Printf(TEXT("%.0f"), Share * 100.0), 330.f, 1006.f, 22.f, Fade(Share < 0.35 ? Red : Ink, Calm), FSpacePaint::Left, FSpacePaint::Mono);

	// What someone has just said, low in the middle: who in small letters, their words under.
	if (Character->HeardFresh() > 0.0)
	{
		const float Fresh = static_cast<float>(Character->HeardFresh());
		const float WordsWidth = FMath::Max(Paint.Measure(Character->HeardWords(), 28.f), Paint.Measure(Character->HeardFrom().ToUpper(), 18.f, FSpacePaint::Bold, 120));
		const float X = Mid - WordsWidth * 0.5f - 30.f;
		Gradient(Paint, X, 812.f, WordsWidth + 60.f, 96.f, FLinearColor(0.f, 0.012f, 0.018f, 0.72f * Fresh), FLinearColor(0.f, 0.006f, 0.01f, 0.5f * Fresh));
		Paint.Rect(X, 812.f, 3.f, 96.f, Fade(Amber, Fresh));
		Label(Paint, Character->HeardFrom(), Mid, 824.f, 17.f, Fade(Amber, Fresh), FSpacePaint::Centre);
		Paint.Text(Character->HeardWords(), Mid, 856.f, 28.f, Fade(Ink, Fresh), FSpacePaint::Centre);
	}

	// The keys, top left, and what is in hand, bottom right: the one held is lit, with the shots left in it.
	float KeyX = 36.f;
	KeyX += Key(Paint, TEXT("F"), TEXT("use, talk"), KeyX, 24.f, .85f) + 22.f;
	KeyX += Key(Paint, TEXT("I"), TEXT("ship, pack, standing"), KeyX, 24.f, .85f) + 22.f;
	KeyX += Key(Paint, TEXT("V"), TEXT("view"), KeyX, 24.f, .85f) + 22.f;
	if (Game && Game->Pack().Count(TEXT("scanner")) > 0)
	{
		const bool bReading = Character->IsSurveying();
		KeyX += Key(Paint, TEXT("5"), bReading ? TEXT("stow") : TEXT("scanner"),KeyX,24.f,.85f) + 22.f;
		if (bReading)
		{
			KeyX += Key(Paint, TEXT("LMB"), TEXT("hold to read"), KeyX,24.f,.60f) + 22.f;
			KeyX += Key(Paint, TEXT("R"), TEXT("notes"),KeyX,24.f,.60f) + 22.f;
			const double Amount = Character->SurveyProgress();
			Paint.Arc(Mid,540.f,14.f,Fade(Ink,.60f),1.5f,0.f,360.f,24.f);
			if (Amount > 0.) { Paint.Arc(Mid,540.f,17.f,Amber,3.4f,0.f,static_cast<float>(360.*Amount)); }
			if (Character->bThirdPerson)
			{
				const FString Reading = Character->ScannerStatus();
				const float Width = Paint.Measure(Reading,24.f) + 42.f;
				Paint.Rect(Mid-.5f*Width,584.f,Width,49.f,Fade(Glass,.85f));
				Paint.Text(Reading,Mid,592.f,24.f,Ink,FSpacePaint::Centre);
			}
		}
	}
	const SpaceRefreshment::FPortion& Portion = Character->Drink();
	if (!Portion.CanReceive())
	{
		const FString Name = Character->DrinkName();
		Key(Paint, TEXT("4"), Portion.bOut ? TEXT("put away") : *Name, KeyX, 24.f, 0.6f);
		if (Portion.bOut)
		{
			const float Width = Paint.Measure(Name, 21.f) + 187.f;
			const float Left = W - Width - 36.f;
			Gradient(Paint, Left, 923.f, Width, 43.f, Fade(Glass, .02f), FLinearColor(.015f,.032f,.04f,.75f), true);
			Paint.Text(Name, Left + 4.f, 931.f, 21.f, Ink);
			for (int32 i = 0; i < SpaceRefreshment::FPortion::Servings; ++i)
			{
				Paint.Disc(W - 182.f + 11.f*i, 945.f, 3.2f, i < Portion.Remaining ? Amber : Fade(GlassDim, .4f));
			}
			Key(Paint, TEXT("LMB"), TEXT("sip"), W - 132.f, 932.f, .63f);
		}
	}
	static const TCHAR* Names[3] = {TEXT("HANDS"), TEXT("PISTOL"), TEXT("RIFLE")};
	static const TCHAR* Glyphs[3] = {TEXT("person"), TEXT("pistol"), TEXT("rifle")};
	float X = W - 36.f;
	for (int32 Index = 2; Index >= 0; --Index)
	{
		const bool bHeld = !Character->IsSurveying() && static_cast<int32>(Character->Held()) == Index;
		const bool bHave = Index == 0 || Character->Carries(static_cast<ESpaceItem>(Index)) >= 0;
		const float Wide = 118.f;
		X -= Wide;
		const FLinearColor Colour = bHeld ? Ink : bHave ? InkDim : Fade(InkDim, 0.35f);
		if (bHeld)
		{
			Gradient(Paint, X, 986.f, Wide, 62.f, Fade(Glass, 0.04f), Fade(Glass, 0.22f));
			Paint.Rect(X, 1046.f, Wide, 3.f, Glass);
		}
		Paint.Text(FString::FromInt(Index + 1), X + 10.f, 992.f, 15.f, Fade(Colour, 0.8f), FSpacePaint::Left, FSpacePaint::Mono);
		Glyph(Paint, Glyphs[Index], X + 30.f, 992.f, 34.f, Colour);
		Label(Paint, Names[Index], X + Wide - 10.f, 1026.f, 12.f, Colour, FSpacePaint::Right);
		if (bHeld && Index > 0)
		{
			Paint.Text(FString::FromInt(Character->RoundsLeft()), X + Wide - 10.f, 992.f, 22.f, Character->RoundsLeft() < 6 ? Amber : Ink, FSpacePaint::Right, FSpacePaint::Mono);
		}
		X -= 8.f;
	}
	// Those of the crew who are out with the pilot: who, how they are, and what they are about.
	if (Game)
	{
		float RowY = 934.f;
		for (const ASpaceNpc* Mate : Game->Followers())
		{
			const double Hale = Mate->HealthShare();
			SpaceUi::Gradient(Paint, 36.f, RowY - 4.f, 330.f, 38.f, SpaceUi::Fade(SpaceUi::Deep, 0.55f), SpaceUi::Fade(SpaceUi::Deep, 0.f), true);
			Paint.Rect(36.f, RowY - 4.f, 3.f, 38.f, Mate->IsFighting() ? SpaceUi::Amber : SpaceUi::Glass);
			SpaceUi::Glyph(Paint, TEXT("person"), 46.f, RowY, 28.f, SpaceUi::Ink);
			Paint.Text(Mate->Name(), 82.f, RowY - 2.f, 17.f, SpaceUi::Ink, FSpacePaint::Left, FSpacePaint::Bold, 40);
			SpaceUi::Label(Paint, Mate->Doing().ToUpper(), 82.f, RowY + 19.f, 11.f, Mate->IsFighting() ? SpaceUi::Amber : SpaceUi::InkDim);
			SpaceUi::Meter(Paint, 262.f, RowY + 8.f, 92.f, 8.f, Hale, SpaceUi::Health(Hale), 8);
			RowY -= 44.f;
		}
	}
}

// --- the ship's instruments ----------------------------------------------------------------

void ASpaceHUD::DrawShip(const ASpaceShip& Ship)
{
	// Laid out for a 1080-line screen and scaled; see SpaceInstruments.
	const float Unit = Canvas->ClipY / 1080.f;
	const float W = Canvas->ClipX / Unit;
	const FSpacePaint Paint(Canvas, Unit);
	const float ViewDegrees = PlayerOwner && PlayerOwner->PlayerCameraManager ? PlayerOwner->PlayerCameraManager->GetFOVAngle() : 84.f;
	const auto Place = [this, Unit](const FVector& World, FVector2D& Out)
	{
		const FVector At = Project(World, false);
		Out = FVector2D(At.X, At.Y) / Unit;
		return At.Z > 0.0;
	};
	if (Ship.IsGunning())
	{
		// At a turret: its sight, where her locked target will be, and how to leave it.
		using namespace SpaceUi;
		const float CX = W * 0.5f;
		const float CY = 540.f;
		for (const float Sign : {-1.f, 1.f})
		{
			Paint.Rect(CX + Sign * 10.f - (Sign < 0.f ? 18.f : 0.f), CY - 1.f, 18.f, 2.f, Glass);
			Paint.Rect(CX - 1.f, CY + Sign * 10.f - (Sign < 0.f ? 18.f : 0.f), 2.f, 18.f, Glass);
		}
		if (const ASpaceRaider* Mark = Ship.LockedRaider())
		{
			FVector2D At;
			if (Place(Ship.LeadOn(*Mark), At))
			{
				Paint.Rect(At.X - 9.f, At.Y - 9.f, 18.f, 2.f, Amber);
				Paint.Rect(At.X - 9.f, At.Y + 7.f, 18.f, 2.f, Amber);
				Paint.Rect(At.X - 9.f, At.Y - 9.f, 2.f, 18.f, Amber);
				Paint.Rect(At.X + 7.f, At.Y - 9.f, 2.f, 18.f, Amber);
			}
		}
		const FSpaceShipClass& Kind = Ship.Class();
		const FString Name = Kind.Turrets.IsValidIndex(Ship.GunnerTurret()) ? Kind.Turrets[Ship.GunnerTurret()].Name.Replace(TEXT("_"), TEXT(" ")) : FString();
		SpaceHudArt::Words(Paint, Sentence(FString::Printf(TEXT("%s turret"), *Name).TrimStart()), CX, 968.f, 22.f, Ink, FSpacePaint::Centre, FSpacePaint::Medium);
		// What the hands need, once, small: the mouse lays and fires as it does everywhere.
		const FMenuLook Look;
		const float Wide = Paint.Measure(TEXT("Leave the turret"), 18.f, FSpacePaint::Medium) + Paint.Measure(TEXT("Crew"), 18.f, FSpacePaint::Medium) + 108.f;
		float KeyX = CX - Wide * .5f;
		KeyX += Key(Paint, TEXT("F"), TEXT("leave the turret"), KeyX, 1008.f, .85f) + 26.f;
		Key(Paint, TEXT("Y"), TEXT("crew"), KeyX, 1008.f, .85f);
		return;
	}
	if (Ship.IsMapOpen())
	{
		SpaceInstruments::Map(Paint, Ship, W, 1080.f);
	}
	else if (const ASpaceGameMode* War = Ship.bTacticalMap ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr)
	{
		War->DrawFleetMap(Paint, W, 1080.f, Place);
	}
	else
	{
		SpaceInstruments::Hud(Paint, Ship, W, 1080.f, ViewDegrees, Place);
		// The pilot's own fighters and wingmen: who flies each, shields and hull.
		const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		const ASpaceBattle* Fight = Game ? Game->Fight() : nullptr;
		float RowY = Ship.FlightCourse() ? 288.f : 64.f;
		for (const ASpaceRaider* Each : Fight ? Fight->Escorts() : TArray<ASpaceRaider*>())
		{
			if (!Each->IsAlive())
			{
				continue;
			}
			const FString Who = Each->Pilot().IsEmpty() ? FString(TEXT("Fighter")) : Each->Pilot();
			SpaceHudArt::Shade(Paint, 34.f, RowY, 190.f, 32.f, .30f);
			SpaceHudArt::Words(Paint, Who, 34.f, RowY - 4.f, 19.f, SpaceUi::Ink);
			SpaceHudArt::Words(Paint, Each->IsRecalled() ? TEXT("Coming home") : TEXT("On your wing"), 34.f, RowY + 17.f, 15.f, SpaceUi::InkDim);
			const auto Bar = [&Paint](const float Y, const double Share, const FLinearColor& Colour)
			{
				SpaceHudArt::Round(Paint, 172.f, Y, 72.f, 3.f, 1.5f, FLinearColor(1.f, 1.f, 1.f, .16f));
				if (Share > .02) { SpaceHudArt::Round(Paint, 172.f, Y, 72.f*static_cast<float>(FMath::Min(Share, 1.)), 3.f, 1.5f, Colour); }
			};
			Bar(RowY + 20.f, Each->ShieldShare(), SpaceUi::Glass);
			Bar(RowY + 27.f, Each->HullShare(), SpaceUi::Health(Each->HullShare()));
			RowY += 46.f;
		}
	}
	// (-ShowDisplays: the three dash displays along the bottom of the view, to look at them without the cockpit.)
	static const bool bShowDisplays = FParse::Param(FCommandLine::Get(), TEXT("ShowDisplays"));
	if (bShowDisplays && !Ship.IsMapOpen())
	{
		for (int32 Index = 0; Index < 3; ++Index)
		{
			if (UTextureRenderTarget2D* Picture = Ship.Display(Index))
			{
				Paint.Picture(Picture, W * 0.5f - 786.f + Index * 528.f, 1080.f - 340.f, 516.f, 322.f);
			}
		}
	}
}
