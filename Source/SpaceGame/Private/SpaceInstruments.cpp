#include "SpaceInstruments.h"

#include "SpaceUi.h"
#include "PlanetActor.h"

#include "Engine/Texture2D.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceCourseDisplay.h"
#include "SpaceHudArt.h"
#include "SpacePaint.h"
#include "SpaceShipCourse.h"
#include "SpaceShipReturn.h"
#include "SpaceSystem.h"

namespace
{
	// One colour of light for everything, as on a real head-up display, with amber for warnings.
	const FLinearColor Glass(0.42f, 0.95f, 1.f, 0.95f);
	const FLinearColor GlassDim(0.42f, 0.95f, 1.f, 0.42f);
	const FLinearColor GlassFaint(0.42f, 0.95f, 1.f, 0.15f);
	const FLinearColor Amber(1.f, 0.66f, 0.18f, 0.95f);
	const FLinearColor AmberDim(1.f, 0.66f, 0.18f, 0.45f);
	const FLinearColor Pane(0.f, 0.03f, 0.045f, 0.62f);
	const FLinearColor Dark(0.f, 0.012f, 0.02f, 1.f);

	using EView = ASpaceShip::EMapView;
	using FP = FSpacePaint;

	FLinearColor Fade(const FLinearColor& Colour, const float Alpha)
	{
		return FLinearColor(Colour.R, Colour.G, Colour.B, Colour.A * Alpha);
	}

	FString Clock(const double Seconds)
	{
		if (Seconds < 0.0 || Seconds > 360000.0)
		{
			return TEXT("--:--");
		}
		const int32 Whole = FMath::RoundToInt32(Seconds);
		return Whole >= 3600 ? FString::Printf(TEXT("%d h %02d"), Whole / 3600, Whole / 60 % 60) : FString::Printf(TEXT("%d:%02d"), Whole / 60, Whole % 60);
	}

	planet::Vec3d ShipM(const ASpaceShip& Ship)
	{
		return PlanetUnreal::ToPlanetPosition(Ship.GetActorLocation());
	}

	// The compass where the ship is: east and north along the ground under it.
	void Compass(const ASpaceShip& Ship, FVector& OutEast, FVector& OutNorth, FVector& OutUp)
	{
		OutUp = Ship.Body() ? Ship.Body()->UpAt(Ship.GetActorLocation()) : Ship.GetActorLocation().GetSafeNormal();
		const FVector Pole = FMath::Abs(OutUp.Z) < 0.999 ? FVector::UpVector : FVector::ForwardVector;
		// (Unreal's Y is the planet's -Y: east is pole x up in the planet's own right-handed frame.)
		OutEast = FVector::CrossProduct(OutUp, Pole).GetSafeNormal();
		OutNorth = FVector::CrossProduct(OutEast, OutUp);
	}

	double HeadingDeg(const FVector& Along, const FVector& East, const FVector& North)
	{
		const double Degrees = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Along, East), FVector::DotProduct(Along, North)));
		return Degrees < 0.0 ? Degrees + 360.0 : Degrees;
	}

	void Diamond(const FP& Paint, const FVector2D& At, const float D, const FLinearColor& Colour, const float Thick = 2.f)
	{
		Paint.Line(At.X - D, At.Y, At.X, At.Y - D, Colour, Thick);
		Paint.Line(At.X, At.Y - D, At.X + D, At.Y, Colour, Thick);
		Paint.Line(At.X + D, At.Y, At.X, At.Y + D, Colour, Thick);
		Paint.Line(At.X, At.Y + D, At.X - D, At.Y, Colour, Thick);
	}

	// The ship as an arrowhead, nose toward Degrees clockwise from up.
	void Caret(const FP& Paint, const FVector2D& At, const float Size, const float Degrees, const FLinearColor& Colour)
	{
		const float A = FMath::DegreesToRadians(Degrees);
		const FVector2D Ahead(FMath::Sin(A), -FMath::Cos(A));
		const FVector2D Side(-Ahead.Y, Ahead.X);
		Paint.Triangle(At + Ahead * Size, At - Ahead * Size * 0.7f + Side * Size * 0.62f, At - Ahead * Size * 0.3f, Colour);
		Paint.Triangle(At + Ahead * Size, At - Ahead * Size * 0.3f, At - Ahead * Size * 0.7f - Side * Size * 0.62f, Colour);
	}

	// The displays are small in the pilot's view (the side ones a hand high at arm's length),
	// so everything on them is big: nothing smaller than Small is ever drawn.
	constexpr float Small = 30.f;
	constexpr float HeaderH = 66.f;

	void Header(const FP& Paint, const FString& Title, const FString& Right, const float W)
	{
		Paint.Rect(0.f, 0.f, W, HeaderH, FLinearColor(0.f, 0.07f, 0.1f, 1.f));
		Paint.Rect(0.f, HeaderH, W, 3.f, Glass);
		Paint.Text(Title, 24.f, 11.f, 40.f, Glass, FP::Left, FP::Bold);
		Paint.Text(Right, W - 24.f, 15.f, 34.f, GlassDim, FP::Right);
	}

	// A label over a value, the commonest thing on any display.
	void Field(const FP& Paint, const FString& Label, const FString& Value, const float X, const float Y, const float Size, const FLinearColor& Colour,
		const FP::EAlign Align = FP::Left)
	{
		Paint.Text(Label, X, Y, Small, GlassDim, Align);
		Paint.Text(Value, X, Y + Small + 2.f, Size, Colour, Align, FP::Mono);
	}

	float MarkerSize(const FSpacePlace& Place)
	{
		return Place.Kind == FSpacePlace::EKind::Star ? 15.f : Place.Kind == FSpacePlace::EKind::Giant ? 11.f : Place.Kind == FSpacePlace::EKind::World ? 8.f
			: Place.Kind == FSpacePlace::EKind::Moon ? 5.f : 5.f;
	}

	// Rule of thumb for the Local view: the planet's own disc, and where the logarithmic scale ends.
	constexpr double LocalDisc = 0.2;
	constexpr double LocalSpan = 0.72;
	constexpr double LocalFarM = 5.0e7;

	/**
	 * The system or the space round the home planet, drawn about a centre: orbits, bodies, the
	 * ship and the course to the destination. Scale is drawing units to one map unit.
	 */
	/** Names on the big map: the ones that matter most first; one that would lie across another waits until it is pointed at. */
	struct FMapNames
	{
		struct FName { FString Words; FVector2D At; float Off; int32 Rank; FLinearColor Colour; };
		TArray<FName> Wanted;
		void Add(const FSpacePlace& Place, const FString& Words, const FVector2D& At, const float Off, const bool bTarget, const bool bHover)
		{
			const int32 Rank = bHover ? 0 : bTarget ? 1 : Place.IsBody() ? 2 : Place.Kind == FSpacePlace::EKind::Station || Place.Kind == FSpacePlace::EKind::Field ? 3 : Place.bServices ? 4 : 5;
			Wanted.Add({Words, At, Off, Rank, bTarget ? Amber : FLinearColor(.93f, .96f, 1.f, bHover ? 1.f : Rank <= 3 ? .86f : .66f)});
		}
		void Draw(const FP& Paint, const float Size, const FBox2D& Within)
		{
			Wanted.StableSort([](const FName& A, const FName& B) { return A.Rank < B.Rank; });
			TArray<FBox2D> Taken;
			for (const FName& Each : Wanted) { const double Mark = Each.Rank <= 3 ? 5. : 3.5; Taken.Add(FBox2D(Each.At-FVector2D(Mark, Mark), Each.At+FVector2D(Mark, Mark))); }
			for (const FName& Each : Wanted)
			{
				const float Type = Each.Rank <= 1 ? Size*1.12f : Size;
				const float Wide = Paint.Measure(Each.Words, Type, FP::Medium), High = Type*1.24f;
				const FVector2D Tries[] = {{Each.Off, -High*.5}, {-Each.Off-Wide, -High*.5}, {-Wide*.5, -Each.Off-High*.8}, {-Wide*.5, Each.Off-2.}};
				for (const FVector2D& Try : Tries)
				{
					const FBox2D Box(Each.At+Try, Each.At+Try+FVector2D(Wide, High));
					if (Each.Rank > 0 && (!Within.IsInside(Box) || Taken.ContainsByPredicate([&Box](const FBox2D& Other) { return Other.Intersect(Box.ExpandBy(2.)); }))) { continue; }
					Taken.Add(Box);
					SpaceHudArt::Shade(Paint, Box.Min.X, Box.Min.Y, Wide, High, .5f, 14.f);
					Paint.Text(Each.Words, Box.Min.X, Box.Min.Y, Type, Each.Colour, FP::Left, FP::Medium);
					break;
				}
			}
		}
	};

	void Schematic(const FP& Paint, const ASpaceShip& Ship, const EView View, const FVector2D& Centre, const float Scale, const float TextSize, const bool bCursor)
	{
		const FSpaceSystem& System = *Ship.StarSystem();
		const auto At = [&](const planet::Vec3d& M)
		{
			const FVector2D P = SpaceInstruments::MapPoint(System, View, M);
			return FVector2D(Centre.X + P.X * Scale, Centre.Y - P.Y * Scale);
		};
		const planet::Vec3d Here = ShipM(Ship);

		if (View == EView::System)
		{
			// The orbits, and the star's glow.
			for (const int32 Body : {static_cast<int32>(FSpaceSystem::Cinder), static_cast<int32>(FSpaceSystem::Kharis), static_cast<int32>(FSpaceSystem::Home),
				static_cast<int32>(FSpaceSystem::Pelagos), static_cast<int32>(FSpaceSystem::Giant)})
			{
				const float Radius = static_cast<float>((At(System.Place(Body).CentreM) - Centre).Size());
				Paint.Arc(Centre.X, Centre.Y, Radius, GlassFaint, 1.5f);
			}
			Paint.Disc(Centre.X, Centre.Y, 26.f * Scale / 300.f + 10.f, FLinearColor(1.f, 0.82f, 0.42f, 0.14f));
		}
		else
		{
			// The planet, its day side toward the sun, and rings at the heights of the station and the moon.
			const float Disc = static_cast<float>(LocalDisc) * Scale;
			Paint.Disc(Centre.X, Centre.Y, Disc, FLinearColor(0.08f, 0.24f, 0.2f, 0.9f));
			const planet::Vec3d ToSun = planet::normalized(System.Place(FSpaceSystem::Sun).CentreM);
			const FVector2D SunWay = FVector2D(planet::dot(ToSun, System.PlaneX()), -planet::dot(ToSun, System.PlaneY())).GetSafeNormal();
			const float SunDeg = FMath::RadiansToDegrees(FMath::Atan2(SunWay.X, -SunWay.Y));
			Paint.Arc(Centre.X, Centre.Y, Disc, FLinearColor(0.5f, 0.95f, 0.75f, 0.95f), 3.f, SunDeg - 90.f, SunDeg + 90.f);
			Paint.Arc(Centre.X, Centre.Y, Disc, GlassDim, 1.5f, SunDeg + 90.f, SunDeg + 270.f);
			for (const int32 Body : {static_cast<int32>(FSpaceSystem::Station), static_cast<int32>(FSpaceSystem::Moon)})
			{
				const float Radius = static_cast<float>((At(System.Place(Body).CentreM) - Centre).Size());
				Paint.Arc(Centre.X, Centre.Y, Radius, GlassFaint, 1.5f, 0.f, 360.f, Body == FSpaceSystem::Station ? 3.f : 0.f);
			}
			// The way to the sun, at the rim.
			const FVector2D Rim = Centre + SunWay * (static_cast<float>(LocalDisc + LocalSpan) * Scale + 26.f);
			Paint.Disc(Rim.X, Rim.Y, 7.f, FLinearColor(1.f, 0.82f, 0.42f, 0.9f));
			Paint.Text(bCursor ? TEXT("Helion") : TEXT("HELION"), Rim.X + 14.f, Rim.Y - TextSize * 0.6f, TextSize * 0.85f, AmberDim);
		}

		// The course: from the ship to the destination.
		const FVector2D ShipAt = At(Here);
		if (Ship.HasDestination() && SpaceInstruments::MapShows(System, View, Ship.Destination()))
		{
			const FVector2D To = At(System.Place(Ship.Destination()).CentreM);
			const FVector2D Way = To - ShipAt;
			const int32 Dashes = FMath::Clamp(FMath::FloorToInt32(Way.Size() / 16.f), 1, 80);
			for (int32 Dash = 0; Dash < Dashes; Dash += 2)
			{
				Paint.Line(ShipAt + Way * (static_cast<float>(Dash) / Dashes), ShipAt + Way * (static_cast<float>(Dash + 1) / Dashes), AmberDim, 2.f);
			}
		}

		FMapNames Names;
		for (int32 Index = 0; Index < System.Num(); ++Index)
		{
			if (!SpaceInstruments::MapShows(System, View, Index))
			{
				continue;
			}
			const FSpacePlace& Place = System.Place(Index);
			const FVector2D P = At(Place.CentreM);
			const bool bTarget = Index == Ship.Destination();
			const bool bHover = bCursor && Index == Ship.MapHover();
			const float Size = MarkerSize(Place) * FMath::Clamp(Scale / 300.f, 0.7f, 1.4f);
			if (Place.IsBody())
			{
				if (!(View == EView::Local && Index == FSpaceSystem::Home))
				{
					Paint.Disc(P.X, P.Y, Size, Place.Colour);
				}
			}
			else if (Place.Kind == FSpacePlace::EKind::Station)
			{
				Paint.Frame(P.X - Size, P.Y - Size, Size * 2.f, Size * 2.f, Place.Colour, 2.f);
				Paint.Rect(P.X - 1.5f, P.Y - 1.5f, 3.f, 3.f, Place.Colour);
			}
			else if (Place.Kind == FSpacePlace::EKind::Field)
			{
				Paint.Disc(P.X - Size * 0.7f, P.Y + Size * 0.3f, Size * 0.45f, Place.Colour);
				Paint.Disc(P.X + Size * 0.6f, P.Y - Size * 0.1f, Size * 0.55f, Place.Colour);
				Paint.Disc(P.X, P.Y - Size * 0.8f, Size * 0.35f, Place.Colour);
			}
			else
			{
				Paint.Triangle(FVector2D(P.X, P.Y - Size * 1.2f), FVector2D(P.X + Size, P.Y + Size * 0.7f), FVector2D(P.X - Size, P.Y + Size * 0.7f), Place.Colour);
			}
			if (bTarget)
			{
				Diamond(Paint, P, Size + 9.f, Amber, 2.f);
			}
			if (bHover)
			{
				Paint.Arc(P.X, P.Y, Size + 15.f, Glass, 2.f);
			}
			if (bCursor)
			{
				if (!(View == EView::Local && Index == FSpaceSystem::Home)) { Names.Add(Place, SpaceUi::Proper(Place.Name), P, Size + 9.f, bTarget, bHover); }
			}
			else if (!(View == EView::Local && Index == FSpaceSystem::Home))
			{
				Paint.Text(Place.Name, P.X + Size + 12.f, P.Y - TextSize * 0.62f, TextSize, bTarget ? Amber : bHover ? Glass : Fade(Glass, 0.8f), FP::Left,
					bTarget || bHover ? FP::Bold : FP::Regular);
			}
		}
		if (bCursor) { Names.Draw(Paint, TextSize, FBox2D(Centre-FVector2D(Scale*1.98, Scale*.985), Centre+FVector2D(Scale*1.98, Scale*.93))); }
		if (View == EView::Local && !bCursor)
		{
			Paint.Text(TEXT("ARDEN"), Centre.X, Centre.Y - TextSize * 0.6f, TextSize, Ship.Destination() == FSpaceSystem::Home ? Amber : Fade(Glass, 0.8f), FP::Centre);
		}

		// The ship: an arrowhead along the way it points, as the map sees it.
		const FVector Nose = Ship.GetActorForwardVector();
		const planet::Vec3d NoseM(Nose.X, -Nose.Y, Nose.Z);
		const FVector2D NoseOnMap(planet::dot(NoseM, System.PlaneX()), -planet::dot(NoseM, System.PlaneY()));
		Caret(Paint, ShipAt, 11.f, FMath::RadiansToDegrees(FMath::Atan2(NoseOnMap.X, -NoseOnMap.Y)), FLinearColor::White);
	}

	/** The planet's surface, longitude across and latitude down, into a rectangle. */
	void SurfaceMap(const FP& Paint, const ASpaceShip& Ship, const float X, const float Y, const float W, const float H, const float TextSize, const bool bCursor)
	{
		const FSpaceSystem& System = *Ship.StarSystem();
		if (UTexture2D* Picture = Ship.PlanetMap())
		{
			Paint.Picture(Picture, X, Y, W, H, FLinearColor(1.f, 1.f, 1.f, 0.95f));
		}
		else
		{
			Paint.Rect(X, Y, W, H, FLinearColor(0.f, 0.05f, 0.08f, 0.8f));
			Paint.Text(TEXT("surveying the planet..."), X + 20.f, Y + 20.f, TextSize, GlassDim);
		}
		for (int32 Lon = -150; Lon <= 150; Lon += 30)
		{
			const float LineX = X + (Lon + 180.f) / 360.f * W;
			Paint.Line(LineX, Y, LineX, Y + H, GlassFaint, 1.f);
		}
		for (int32 Lat = -60; Lat <= 60; Lat += 30)
		{
			const float LineY = Y + (90.f - Lat) / 180.f * H;
			Paint.Line(X, LineY, X + W, LineY, Lat == 0 ? GlassDim : GlassFaint, 1.f);
		}
		const auto At = [X, Y, W, H](const FVector2D& Degrees)
		{
			return FVector2D(X + (Degrees.X + 180.0) / 360.0 * W, Y + (90.0 - Degrees.Y) / 180.0 * H);
		};
		// Where the sun is overhead: the middle of the day side.
		const FVector2D Noon = At(FSpaceSystem::DegreesAt(planet::normalized(System.Place(FSpaceSystem::Sun).CentreM)));
		for (int32 Ray = 0; Ray < 8; ++Ray)
		{
			const float Angle = Ray * UE_PI / 4.f;
			Paint.Line(Noon.X + FMath::Cos(Angle) * 7.f, Noon.Y + FMath::Sin(Angle) * 7.f, Noon.X + FMath::Cos(Angle) * 13.f, Noon.Y + FMath::Sin(Angle) * 13.f, Amber, 1.5f);
		}
		Paint.Text(TEXT("noon"), Noon.X + 16.f, Noon.Y - TextSize * 0.6f, TextSize * 0.85f, AmberDim);

		// (The cockpit's small display keeps to the five; the big map has every place there is on this ground.)
		TArray<int32, TInlineAllocator<96>> Which;
		if (bCursor) { for (int32 Index = 0; Index < System.Num(); ++Index) { if (SpaceInstruments::MapShows(System, EView::Surface, Index)) { Which.Add(Index); } } }
		else { Which.Append({static_cast<int32>(FSpaceSystem::Station), static_cast<int32>(FSpaceSystem::Outpost), static_cast<int32>(FSpaceSystem::Camp), static_cast<int32>(FSpaceSystem::Meridian), static_cast<int32>(FSpaceSystem::Mark)}); }
		FMapNames Names;
		for (const int32 Index : Which)
		{
			const FSpacePlace& Place = System.Place(Index);
			if (!Place.bExists)
			{
				continue;
			}
			const FVector2D P = At(FSpaceSystem::DegreesAt(planet::normalized(Place.CentreM)));
			const bool bTarget = Index == Ship.Destination();
			const bool bHover = bCursor && Index == Ship.MapHover();
			if (Place.Kind == FSpacePlace::EKind::Station)
			{
				Paint.Frame(P.X - 6.f, P.Y - 6.f, 12.f, 12.f, Place.Colour, 2.f);
			}
			else
			{
				Paint.Triangle(FVector2D(P.X, P.Y - 8.f), FVector2D(P.X + 7.f, P.Y + 5.f), FVector2D(P.X - 7.f, P.Y + 5.f), Place.Colour);
			}
			if (bTarget)
			{
				Diamond(Paint, P, 15.f, Amber, 2.f);
			}
			if (bHover)
			{
				Paint.Arc(P.X, P.Y, 20.f, Glass, 2.f);
			}
			if (bCursor)
			{
				Names.Add(Place, SpaceUi::Proper(Place.Name) + (Place.Kind == FSpacePlace::EKind::Station ? TEXT(" (overhead)") : TEXT("")), P, 13.f, bTarget, bHover);
				continue;
			}
			Paint.Text(Place.Kind == FSpacePlace::EKind::Station ? Place.Name + TEXT(" (overhead)") : Place.Name, P.X + 18.f, P.Y - TextSize * 0.62f, TextSize,
				bTarget ? Amber : Glass, FP::Left, bTarget || bHover ? FP::Bold : FP::Regular);
		}
		if (bCursor) { Names.Draw(Paint, TextSize, FBox2D(FVector2D(X+6., Y+6.), FVector2D(X+W-6., Y+H-6.))); }
		const FVector2D Here = At(Ship.PlaceOnMap());
		FVector East, North, Up;
		Compass(Ship, East, North, Up);
		Caret(Paint, Here, 11.f, static_cast<float>(HeadingDeg(Ship.GetActorForwardVector(), East, North)), FLinearColor::White);

		if (bCursor)
		{
			const FVector2D C = Ship.MapCursor();
			const FVector2D Cursor(X + (C.X + 2.f) / 4.f * W, Y + (1.f - C.Y) / 2.f * H);
			Paint.Line(X, Cursor.Y, Cursor.X - 12.f, Cursor.Y, GlassDim, 1.f);
			Paint.Line(Cursor.X + 12.f, Cursor.Y, X + W, Cursor.Y, GlassDim, 1.f);
			Paint.Line(Cursor.X, Y, Cursor.X, Cursor.Y - 12.f, GlassDim, 1.f);
			Paint.Line(Cursor.X, Cursor.Y + 12.f, Cursor.X, Y + H, GlassDim, 1.f);
			Paint.Rect(Cursor.X - 2.f, Cursor.Y - 2.f, 4.f, 4.f, Glass);
		}
	}

	FString DriveWords(const ASpaceShip& Ship, FLinearColor& OutColour)
	{
		const ASpaceShip::EJump State = Ship.JumpState();
		OutColour = Amber;
		if (State == ASpaceShip::EJump::Spooling)
		{
			return FString::Printf(TEXT("SPOOLING %.0f%%"), Ship.JumpProgress() * 100.0);
		}
		if (State != ASpaceShip::EJump::None)
		{
			return TEXT("IN HYPERSPACE");
		}
		const FString Blocked = Ship.JumpBlocked();
		if (Blocked.IsEmpty())
		{
			OutColour = Glass;
			return TEXT("READY");
		}
		OutColour = Ship.HasDestination() ? Amber : GlassDim;
		return Blocked;
	}

	// --- the three displays -----------------------------------------------------------------

	void NavigationDisplay(const FP& Paint, const ASpaceShip& Ship)
	{
		const FSpaceSystem& System = *Ship.StarSystem();
		const float W = SpaceInstruments::DisplayW;
		Header(Paint, TEXT("NAVIGATION"), Ship.IsLanded() ? FString(TEXT("LANDED")) : FString(), W);

		// The destination: its name, how far, how long.
		if (Ship.HasDestination())
		{
			const FSpacePlace& Place = System.Place(Ship.Destination());
			Paint.Text(Place.Name, 24.f, 80.f, 84.f, Amber, FP::Left, FP::Bold);
			Paint.Text(Place.What, 28.f, 172.f, Small, AmberDim);
			Paint.Text(SpaceInstruments::Metres(Ship.DestinationDistanceM()), 24.f, 214.f, 70.f, Glass, FP::Left, FP::Mono);
			Paint.Text(Clock(Ship.DestinationEtaSeconds()), W - 24.f, 222.f, 60.f, GlassDim, FP::Right, FP::Mono);
		}
		else
		{
			Paint.Text(TEXT("NO DESTINATION"), 24.f, 92.f, 64.f, GlassDim, FP::Left, FP::Bold);
			Paint.Text(TEXT("M  map       T  next place"), 28.f, 190.f, 36.f, GlassDim);
		}
		Paint.Rect(24.f, 312.f, W - 48.f, 2.f, GlassFaint);

		// The hyperdrive: what it is doing, and the fuel.
		FLinearColor Colour;
		const FString Drive = DriveWords(Ship, Colour);
		Paint.Text(TEXT("JUMP"), 24.f, 328.f, Small, GlassDim);
		Paint.Text(Drive, 130.f, 318.f, 50.f, Colour, FP::Left, FP::Bold);
		const float BarX = 130.f;
		const float BarW = W - 24.f - BarX - 130.f;
		Paint.Text(TEXT("FUEL"), 24.f, 398.f, Small, GlassDim);
		Paint.Bar(BarX, 402.f, BarW, 26.f, Ship.JumpFuel(), Ship.JumpFuel() < 0.2 || Ship.IsRefuelling() ? Amber : Glass);
		if (Ship.HasDestination() && !Ship.IsRefuelling())
		{
			// What this jump would take, cut from the top of what there is.
			const float Cost = static_cast<float>(FMath::Min(Ship.JumpCost(), Ship.JumpFuel()));
			Paint.Rect(BarX + BarW * static_cast<float>(Ship.JumpFuel() - Cost), 402.f, BarW * Cost, 26.f, Amber);
		}
		Paint.Text(FString::Printf(TEXT("%.0f%%"), Ship.JumpFuel() * 100.0), W - 24.f, 392.f, 40.f, Glass, FP::Right, FP::Mono);
		Paint.Text(TEXT("DRIVE"), 24.f, 452.f, Small, GlassDim);
		Paint.Bar(BarX, 456.f, BarW, 26.f, Ship.JumpState() == ASpaceShip::EJump::Spooling ? Ship.JumpProgress() : Ship.DriveCharge(),
			Ship.DriveCharge() < 1.0 || Ship.JumpState() != ASpaceShip::EJump::None ? Amber : Glass);
		Paint.Rect(24.f, 506.f, W - 48.f, 2.f, GlassFaint);

		// The cruise drive, and the room there is.
		Paint.Text(TEXT("CRUISE"), 24.f, 522.f, Small, GlassDim);
		const FString CruiseBlocked = Ship.CruiseBlocked();
		Paint.Text(Ship.IsCruising() ? FString::Printf(TEXT("ON  %.0f%%"), Ship.CruiseThrottle() * 100.0) : CruiseBlocked.IsEmpty() ? FString(TEXT("READY")) : CruiseBlocked,
			24.f, 556.f, 54.f, Ship.IsCruising() ? Amber : CruiseBlocked.IsEmpty() ? Glass : GlassDim, FP::Left, FP::Bold);
		Field(Paint, TEXT("ROOM"), SpaceInstruments::Metres(Ship.ClearanceM()), W - 24.f, 522.f, 50.f, Glass, FP::Right);
	}

	void TouchdownMark(const FP& Paint,const FVector2D& At,const FLinearColor& Ink,float Radius)
	{
		Paint.Arc(At.X,At.Y,Radius,FLinearColor(.006f,.016f,.022f,.94f),5.f);
		Paint.Arc(At.X,At.Y,Radius,Ink,2.1f);
		for (const auto Sign : {-1.f,1.f})
		{
			Paint.Line(At.X+Sign*(Radius-2.f),At.Y,At.X+Sign*(Radius+4.f),At.Y,Ink,1.8f);
			Paint.Line(At.X,At.Y+Sign*(Radius-2.f),At.X,At.Y+Sign*(Radius+4.f),Ink,1.8f);
		}
	}

	void LandingPage(const FP& Paint, const ASpaceShip& Ship, const ASpaceShip::FPad& Pad)
	{
		const float W = SpaceInstruments::DisplayW;
		const float H = SpaceInstruments::DisplayH;
		Header(Paint, Ship.IsAutoLanding() ? TEXT("LANDING  ·  AUTOMATIC") : TEXT("LANDING"), Pad.Callsign(), W);
		// Looking down on the pad, its nose direction up the display.
		const FVector Right = FVector::CrossProduct(Pad.Up, Pad.Nose);
		const FVector Offset = Ship.GetActorLocation() - Pad.CentreCm;
		const double Ahead = FVector::DotProduct(Offset, Pad.Nose) * 0.01;
		const double Aside = FVector::DotProduct(Offset, Right) * 0.01;
		const double Above = FVector::DotProduct(Offset, Pad.Up) * 0.01 - Ship.Class().GearM;
		const double Level = FMath::Sqrt(Ahead * Ahead + Aside * Aside);
		const FVector2D Middle(320.f, 356.f);
		const float Reach = 262.f;
		const double SpanM = FMath::Max(Pad.SizeM * 0.9, Level * 1.25);
		const float PerM = Reach / static_cast<float>(SpanM);
		const float Half = static_cast<float>(Pad.SizeM) * 0.5f * PerM;
		Paint.Frame(Middle.X - Half, Middle.Y - Half, Half * 2.f, Half * 2.f, Glass, 2.5f);
		Paint.Line(Middle.X - Half * 0.4f, Middle.Y, Middle.X + Half * 0.4f, Middle.Y, GlassDim, 2.f);
		Paint.Line(Middle.X, Middle.Y + Half * 0.4f, Middle.X, Middle.Y - Half * 0.7f, GlassDim, 2.f);
		Paint.Triangle(FVector2D(Middle.X, Middle.Y - Half * 0.95f), FVector2D(Middle.X + Half * 0.14f, Middle.Y - Half * 0.7f),
			FVector2D(Middle.X - Half * 0.14f, Middle.Y - Half * 0.7f), GlassDim);
		for (const float Ring : {0.5f, 1.f})
		{
			Paint.Arc(Middle.X, Middle.Y, Reach * Ring, GlassFaint, 1.5f, 0.f, 360.f, 4.f);
		}
		Paint.Text(SpaceInstruments::Metres(SpanM), Middle.X + Reach * 0.74f, Middle.Y - Reach * 0.74f - 34.f, Small, GlassDim);
		// The ship, where it is over the pad and which way it points.
		const FVector Nose = Ship.GetActorForwardVector();
		const float Turn = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Nose, Right), FVector::DotProduct(Nose, Pad.Nose)));
		const FVector2D ShipAt(Middle.X + FMath::Clamp(static_cast<float>(Aside) * PerM, -Reach, Reach), Middle.Y - FMath::Clamp(static_cast<float>(Ahead) * PerM, -Reach, Reach));
		Caret(Paint, ShipAt, FMath::Max(10.5f * PerM, 12.f), Turn, Amber);
		const auto Prediction = Ship.HoverCue();
		if (Prediction.Touchdown)
		{
			const FVector2D Travel(Prediction.OffsetM.y,-Prediction.OffsetM.x);
			const FVector2D Mark = ShipAt+Travel.GetRotated(Turn)*PerM;
			if ((Mark-Middle).Size() < Reach)
			{
				Paint.Line(ShipAt.X,ShipAt.Y,Mark.X,Mark.Y,Glass,2.f);
				TouchdownMark(Paint,Mark,Glass,9.f);
			}
		}

		const float X = 640.f;
		const double Sink = -FVector::DotProduct(Ship.Velocity(), Pad.Up) * 0.01;
		Field(Paint, TEXT("OFF CENTRE"), SpaceInstruments::Metres(Level), X, 84.f, 64.f, Level < Pad.SizeM * 0.3 ? Glass : Amber);
		Field(Paint, TEXT("HEIGHT"), SpaceInstruments::Metres(FMath::Max(Above, 0.0)), X, 212.f, 64.f, Glass);
		Field(Paint, TEXT("SINK"), FString::Printf(TEXT("%.1f m/s"), FMath::Abs(Sink) < 0.05 ? 0.0 : Sink), X, 340.f, 64.f, Sink > 12.0 && Above < 60.0 ? Amber : Glass);
		Paint.Text(Ship.IsLanded() ? TEXT("DOWN") : Ship.IsAutoLanding() ? TEXT("L  hand back") : TEXT("L  autoland"), X, 480.f, Ship.IsLanded() ? 70.f : 40.f,
			Ship.IsLanded() ? Glass : GlassDim, FP::Left, FP::Bold);
		if (Ship.IsRefuelling())
		{
			Paint.Text(TEXT("TAKING ON FUEL"), X, 570.f, 36.f, Amber, FP::Left, FP::Bold);
		}
	}

	void MovingMap(const FP& Paint, const ASpaceShip& Ship)
	{
		const FSpaceSystem& System = *Ship.StarSystem();
		const float W = SpaceInstruments::DisplayW;
		const float H = SpaceInstruments::DisplayH;
		if (Ship.Body() && Ship.Body()->SystemPlace >= 0)
		{
			// Over another world: nobody has charted it. What the display can say is which world it is, how high
			// she is over it, and which way anything built there lies.
			const FSpacePlace& World = System.Place(Ship.Body()->SystemPlace);
			Header(Paint, World.Name, World.What.ToUpper(), W);
			Paint.Text(TEXT("NO SURVEY CHART"), W * 0.5f, H * 0.3f, 54.f, GlassDim, FP::Centre, FP::Bold);
			Paint.Text(FString::Printf(TEXT("%s above its ground"), *SpaceInstruments::Metres(Ship.AltitudeM())), W * 0.5f, H * 0.3f + 74.f, 34.f, Glass, FP::Centre);
			float Line = H * 0.3f + 150.f;
			for (int32 Index = 0; Index < FSpaceSystem::Count; ++Index)
			{
				const FSpacePlace& Place = System.Place(Index);
				if (Place.bExists && Place.Ground == Ship.Body()->SystemPlace)
				{
					const double Far = FVector::Dist(PlanetUnreal::Position(Place.CentreM), Ship.GetActorLocation()) * 0.01;
					Paint.Text(FString::Printf(TEXT("%s   %s"), *Place.Name, *SpaceInstruments::Metres(Far)), W * 0.5f, Line, 38.f, Ship.Destination() == Index ? Amber : Place.Colour, FP::Centre, FP::Bold);
					Line += 54.f;
				}
			}
			return;
		}
		const FVector2D Here = Ship.PlaceOnMap();
		const double Altitude = Ship.AltitudeM();
		// The higher, the more of the planet is shown: from six degrees each way to the whole of it.
		const double Span = FMath::Clamp(6.0 + Altitude / 4000.0, 6.0, 90.0);
		const float Top = HeaderH;
		const float MapH = H - Top;
		const double SpanX = Span * W / MapH;
		const auto At = [&](const FVector2D& Degrees)
		{
			double DX = Degrees.X - Here.X;
			DX = FMath::Fmod(DX + 540.0, 360.0) - 180.0;
			return FVector2D(W * 0.5 + DX / SpanX * W * 0.5, Top + MapH * 0.5 - (Degrees.Y - Here.Y) / Span * MapH * 0.5);
		};
		if (UTexture2D* Picture = Ship.PlanetMap())
		{
			const float U0 = static_cast<float>((Here.X - SpanX + 180.0) / 360.0);
			const float U1 = static_cast<float>((Here.X + SpanX + 180.0) / 360.0);
			const float V0 = static_cast<float>((90.0 - Here.Y - Span) / 180.0);
			const float V1 = static_cast<float>((90.0 - Here.Y + Span) / 180.0);
			// (Beyond the poles there is no map: the picture is cut to what exists.)
			const float CutTop = FMath::Clamp(-V0 / (V1 - V0), 0.f, 1.f);
			const float CutBottom = FMath::Clamp((V1 - 1.f) / (V1 - V0), 0.f, 1.f);
			Paint.Picture(Picture, 0.f, Top + MapH * CutTop, W, MapH * (1.f - CutTop - CutBottom), FLinearColor(0.8f, 0.9f, 0.9f, 1.f), U0,
				FMath::Lerp(V0, V1, CutTop), U1, FMath::Lerp(V0, V1, 1.f - CutBottom));
		}
		// A square of latitude and longitude lines.
		const double Every = Span > 60.0 ? 30.0 : Span > 20.0 ? 10.0 : Span > 8.0 ? 5.0 : 2.0;
		for (double Lat = FMath::CeilToDouble((Here.Y - Span) / Every) * Every; Lat <= Here.Y + Span; Lat += Every)
		{
			const float LineY = static_cast<float>(At(FVector2D(Here.X, Lat)).Y);
			Paint.Line(0.f, LineY, W, LineY, GlassFaint, 1.f);
		}
		for (double Lon = FMath::CeilToDouble((Here.X - SpanX) / Every) * Every; Lon <= Here.X + SpanX; Lon += Every)
		{
			const float LineX = static_cast<float>(At(FVector2D(Lon, Here.Y)).X);
			Paint.Line(LineX, Top, LineX, H, GlassFaint, 1.f);
		}
		const FVector2D Middle(W * 0.5f, Top + MapH * 0.5f);
		for (const int32 Index : {static_cast<int32>(FSpaceSystem::Station), static_cast<int32>(FSpaceSystem::Outpost), static_cast<int32>(FSpaceSystem::Camp), static_cast<int32>(FSpaceSystem::Meridian), static_cast<int32>(FSpaceSystem::Mark)})
		{
			const FSpacePlace& Place = System.Place(Index);
			if (!Place.bExists)
			{
				continue;
			}
			const bool bTarget = Index == Ship.Destination();
			FVector2D P = At(FSpaceSystem::DegreesAt(planet::normalized(Place.CentreM)));
			const bool bInside = P.X > 30.f && P.X < W - 30.f && P.Y > Top + 30.f && P.Y < H - 30.f;
			if (!bInside)
			{
				if (!bTarget)
				{
					continue;
				}
				// Off the map: an arrow at its edge, toward the destination.
				const FVector2D Way = (P - Middle).GetSafeNormal();
				const float Far = FMath::Min((W * 0.5f - 46.f) / FMath::Max(FMath::Abs(Way.X), 0.001f), (MapH * 0.5f - 46.f) / FMath::Max(FMath::Abs(Way.Y), 0.001f));
				P = Middle + Way * Far;
				Caret(Paint, P, 16.f, FMath::RadiansToDegrees(FMath::Atan2(Way.X, -Way.Y)), Amber);
				continue;
			}
			if (Place.Kind == FSpacePlace::EKind::Station)
			{
				Paint.Frame(P.X - 8.f, P.Y - 8.f, 16.f, 16.f, Place.Colour, 2.5f);
			}
			else
			{
				Paint.Triangle(FVector2D(P.X, P.Y - 11.f), FVector2D(P.X + 10.f, P.Y + 7.f), FVector2D(P.X - 10.f, P.Y + 7.f), Place.Colour);
			}
			if (bTarget)
			{
				Diamond(Paint, P, 20.f, Amber, 2.5f);
			}
			Paint.Text(Place.Name, P.X + 26.f, P.Y - 22.f, 36.f, bTarget ? Amber : Glass, FP::Left, FP::Bold);
		}
		FVector East, North, Up;
		Compass(Ship, East, North, Up);
		Caret(Paint, Middle, 22.f, static_cast<float>(HeadingDeg(Ship.GetActorForwardVector(), East, North)), FLinearColor::White);
		Header(Paint, TEXT("ARDEN"), FSpaceSystem::DegreesText(Here), W);
		Paint.Text(FString::Printf(TEXT("%.0f° across"), SpanX * 2.0), 26.f, H - 36.f, 20.f, GlassDim);
	}

	void SituationDisplay(const FP& Paint, const ASpaceShip& Ship)
	{
		const float W = SpaceInstruments::DisplayW;
		const float H = SpaceInstruments::DisplayH;
		const ASpaceShip::FPad* Pad = Ship.IsLanded() ? Ship.PadInReach() : Ship.LandingPad();
		if (Pad && (Ship.IsAutoLanding() || FVector::Dist(Pad->CentreCm, Ship.GetActorLocation()) < 150000.0))
		{
			LandingPage(Paint, Ship, *Pad);
		}
		else if (Ship.AltitudeM() < 1.2e6)
		{
			MovingMap(Paint, Ship);
		}
		else
		{
			const bool bLocal = Ship.AltitudeM() < 8.0e7;
			Schematic(Paint, Ship, bLocal ? EView::Local : EView::System, FVector2D(W * 0.5f, HeaderH + (H - HeaderH) * 0.5f), (H - HeaderH) * 0.5f - 8.f, 32.f, false);
			Header(Paint, bLocal ? TEXT("ARDEN SPACE") : TEXT("HELION SYSTEM"), TEXT("M  map"), W);
		}
	}

	void SystemsDisplay(const FP& Paint, const ASpaceShip& Ship)
	{
		const float W = SpaceInstruments::DisplayW;
		Header(Paint, TEXT("SYSTEMS"), Ship.IsDecoupled() ? TEXT("DRIFTING") : Ship.IsCruising() ? TEXT("CRUISE") : Ship.IsAutoLanding() ? TEXT("AUTOLAND") : TEXT(""), W);
		// The reactor's six shares, as three columns of four, each over what its system has in hand.
		const TCHAR* Names[3] = {TEXT("ENG"), TEXT("WEP"), TEXT("SHD")};
		const double Levels[3] = {Ship.Thrust(), Ship.Capacitor(), Ship.Shield()};
		for (int32 Column = 0; Column < 3; ++Column)
		{
			const float X = 24.f + Column * 178.f;
			Paint.Text(Names[Column], X + 77.f, 78.f, 44.f, Glass, FP::Centre, FP::Bold);
			for (int32 Pip = 0; Pip < 4; ++Pip)
			{
				const float PipY = 334.f - Pip * 66.f;
				if (Pip < Ship.Pips(Column))
				{
					Paint.Rect(X, PipY, 154.f, 54.f, Glass);
				}
				else
				{
					Paint.Frame(X, PipY, 154.f, 54.f, GlassFaint, 3.f);
				}
			}
			const bool bLow = Column == 1 && Ship.Capacitor() < 0.15;
			Paint.Bar(X, 410.f, 154.f, 22.f, Levels[Column], bLow ? Amber : Glass);
		}
		// Right: heat, fuel, the drive and the hull, as bars one under another.
		const float X = 590.f;
		const float BarW = W - 24.f - X;
		const auto Gauge = [&](const TCHAR* Label, const double Level, const float Y, const bool bWarn)
		{
			Paint.Text(Label, X, Y, Small, bWarn ? Amber : GlassDim);
			Paint.Text(FString::Printf(TEXT("%.0f"), Level * 100.0), X + BarW, Y - 6.f, 40.f, bWarn ? Amber : Glass, FP::Right, FP::Mono);
			Paint.Bar(X, Y + 44.f, BarW, 22.f, Level, bWarn ? Amber : Glass);
		};
		Gauge(TEXT("GUN HEAT"), Ship.Heat(), 84.f, Ship.Heat() > 0.75);
		Gauge(TEXT("JUMP FUEL"), Ship.JumpFuel(), 176.f, Ship.JumpFuel() < 0.2);
		Gauge(TEXT("DRIVE"), Ship.DriveCharge(), 268.f, Ship.DriveCharge() < 1.0);
		Gauge(TEXT("HULL"), Ship.HullLevel(), 360.f, Ship.HullLevel() < 0.35);
		Paint.Rect(24.f, 458.f, W - 48.f, 2.f, GlassFaint);

		// Speed against the most the place allows, and the state of the gear.
		Field(Paint, TEXT("SPEED"), SpaceInstruments::Speed(Ship.SpeedMps()), 24.f, 474.f, 62.f, Glass);
		Field(Paint, TEXT("LIMIT"), SpaceInstruments::Speed(Ship.TopSpeedMps() * (Ship.IsCruising() ? 1.0 : Ship.Handling().Governor)), 420.f, 474.f, 62.f, GlassDim);
		Paint.Text(Ship.IsLanded() ? TEXT("LANDED") : Ship.PadInReach() ? TEXT("PAD NEAR") : TEXT(""), W - 24.f, 510.f, 50.f, Ship.IsLanded() ? Glass : Amber, FP::Right, FP::Bold);
		if (Ship.HasMovingGear() || Ship.HasRampDoor())
		{
			const auto State = [](const bool bHas, const double Now, const bool bGoing, const TCHAR* Out, const TCHAR* In)
			{
				return !bHas ? FString() : Now >= 0.999 ? FString(Out) : Now <= 0.001 ? FString(In) : FString(bGoing ? TEXT("v") : TEXT("^"));
			};
			const FString Gear = State(Ship.HasMovingGear(), Ship.GearState(), Ship.IsGearGoingDown(), TEXT("DOWN"), TEXT("UP"));
			const FString Ramp = State(Ship.HasRampDoor(), Ship.RampState(), Ship.IsRampGoingOpen(), TEXT("OPEN"), TEXT("SHUT"));
			const bool bWarn = (!Ship.IsLanded() && !Ship.IsRampShut()) || (Ship.IsLanded() && !Ship.IsGearDown());
			Paint.Text(FString::Printf(TEXT("GEAR %s   RAMP %s"), *Gear, *Ramp), W - 24.f, 474.f, Small, bWarn ? Amber : GlassDim, FP::Right);
		}
		// Along the foot: every bay of her machinery as a block, green to red as it is sound or hurt,
		// dark when empty or switched off; a dead one blinks.
		const TArray<FSpaceBay>& Bays = Ship.Machinery().Bays();
		const float Each = (W - 48.f) / FMath::Max(Bays.Num(), 1);
		const bool bBlink = FMath::Fmod(FPlatformTime::Seconds(), 0.8) < 0.4;
		for (int32 Index = 0; Index < Bays.Num(); ++Index)
		{
			const FSpaceBay& Bay = Bays[Index];
			const float X0 = 24.f + Index * Each;
			if (!Bay.IsFitted() || !Bay.bOn)
			{
				Paint.Frame(X0, 594.f, Each - 5.f, 24.f, GlassFaint, 2.f);
				continue;
			}
			const float Sound = Bay.Health;
			const FLinearColor Colour = Bay.IsFailed() ? FLinearColor(1.f, 0.2f, 0.14f, bBlink ? 0.95f : 0.25f) : Sound < 0.6f ? Amber : Sound < 0.95f ? FLinearColor(0.75f, 0.9f, 0.4f, 0.95f) : Glass;
			Paint.Rect(X0, 594.f, Each - 5.f, 24.f, FLinearColor(Colour.R, Colour.G, Colour.B, Colour.A * 0.25f));
			Paint.Rect(X0, 594.f + 24.f * (1.f - Sound), Each - 5.f, 24.f * Sound, Colour);
		}
	}
}

// --- shared sums ------------------------------------------------------------------------------

FString SpaceInstruments::Metres(const double M)
{
	const double A = FMath::Abs(M);
	return A >= 1.0e9 ? FString::Printf(TEXT("%.2f M km"), M / 1.0e9) : A >= 1.0e7 ? FString::Printf(TEXT("%.0f,%03d km"), FMath::FloorToDouble(M / 1.0e6),
		static_cast<int32>(FMath::Fmod(A / 1000.0, 1000.0))) : A >= 1.0e5 ? FString::Printf(TEXT("%.0f km"), M / 1000.0)
		: A >= 10000.0 ? FString::Printf(TEXT("%.1f km"), M / 1000.0) : FString::Printf(TEXT("%.0f m"), M);
}

FString SpaceInstruments::Speed(const double Mps)
{
	return Mps >= 1.0e6 ? FString::Printf(TEXT("%.0f km/s"), Mps / 1000.0) : Mps >= 10000.0 ? FString::Printf(TEXT("%.1f km/s"), Mps / 1000.0)
		: FString::Printf(TEXT("%.0f m/s"), Mps);
}

FVector2D SpaceInstruments::MapPoint(const FSpaceSystem& System, const EView View, const planet::Vec3d& AtM)
{
	if (View == EView::Surface)
	{
		const FVector2D Degrees = FSpaceSystem::DegreesAt(planet::normalized(AtM));
		return FVector2D(Degrees.X / 90.0, Degrees.Y / 90.0);
	}
	if (View == EView::System)
	{
		const auto Orbit = [&System](const planet::Vec3d& M)
		{
			const FVector2D P = System.OnPlane(M);
			const double R = P.Size();
			const double Outer = System.SunDistanceM() * 3.3;
			return R < 1.0 ? FVector2D::ZeroVector : P / R * (0.9 * FMath::Pow(FMath::Min(R / Outer, 1.25), 0.55));
		};
		const planet::Vec3d GiantM = System.Place(FSpaceSystem::Giant).CentreM;
		const planet::Vec3d Off = AtM - GiantM;
		const double Far = planet::length(Off);
		if (System.IsByGiant(AtM) && Far > System.Place(FSpaceSystem::Giant).RadiusM * 0.5)
		{
			// What is in the giant's own space is drawn beside it, further out the further it is.
			FVector2D Way(planet::dot(Off, System.PlaneX()), planet::dot(Off, System.PlaneY()));
			Way = Way.IsNearlyZero() ? FVector2D(1.0, 0.0) : Way.GetSafeNormal();
			return Orbit(GiantM) + Way * (0.07 + 0.045 * FMath::LogX(10.0, Far / System.Place(FSpaceSystem::Giant).RadiusM + 1.0));
		}
		return Orbit(AtM);
	}
	const double Distance = planet::length(AtM);
	FVector2D P(planet::dot(AtM, System.PlaneX()), planet::dot(AtM, System.PlaneY()));
	const double Flat = P.Size();
	P = Flat > 1.0 ? P / Flat : FVector2D(1.0, 0.0);
	const double Radius = System.HomeRadiusM();
	if (Distance <= Radius * 1.003)
	{
		// On the ground: where it is on the planet's disc, seen from above the orbits.
		return P * (LocalDisc * FMath::Min(Flat / Radius, 1.0));
	}
	// (The logarithm is raised to a power under one, which opens out the crowded space close to the planet.)
	return P * FMath::Min(LocalDisc + LocalSpan * FMath::Pow(FMath::Loge(Distance / Radius) / FMath::Loge(LocalFarM / Radius), 0.6), 0.98);
}

bool SpaceInstruments::MapShows(const FSpaceSystem& System, const EView View, const int32 Place)
{
	if (!System.Place(Place).bExists || View == EView::Galaxy)
	{
		return false;
	}
	if (Place >= FSpaceSystem::Count)
	{
		// The places the system was given besides its bodies (another star's, and the gates): by what and where they are.
		return MapViewFor(System, Place) == View || (View == EView::Local && MapViewFor(System, Place) == EView::Surface);
	}
	switch (View)
	{
	case EView::System:
		return Place == FSpaceSystem::Sun || Place == FSpaceSystem::Cinder || Place == FSpaceSystem::Kharis || Place == FSpaceSystem::Home
			|| Place == FSpaceSystem::Pelagos || Place == FSpaceSystem::Giant || Place == FSpaceSystem::Anchorage || Place == FSpaceSystem::Rings
			|| Place == FSpaceSystem::Kiln || Place == FSpaceSystem::Hale || Place == FSpaceSystem::Vesper;
	case EView::Local:
		return Place == FSpaceSystem::Home || Place == FSpaceSystem::Moon || Place == FSpaceSystem::Station || Place == FSpaceSystem::Outpost || Place == FSpaceSystem::Mark
			|| Place == FSpaceSystem::Shoals || Place == FSpaceSystem::Camp || Place == FSpaceSystem::Meridian || Place == FSpaceSystem::Tycho;
	default:
		return Place == FSpaceSystem::Station || Place == FSpaceSystem::Outpost || Place == FSpaceSystem::Mark || Place == FSpaceSystem::Camp || Place == FSpaceSystem::Meridian;
	}
}

EView SpaceInstruments::MapViewFor(const FSpaceSystem& System, const int32 Place)
{
	if (Place < FSpaceSystem::Count)
	{
		return MapViewFor(Place);
	}
	const FSpacePlace& It = System.Place(Place);
	if (It.Kind == FSpacePlace::EKind::Gate)
	{
		return EView::System;
	}
	if (It.IsOnGround())
	{
		return It.Ground < 0 ? EView::Surface : It.Ground == FSpaceSystem::Moon ? EView::Local : EView::System;
	}
	return System.IsByGiant(It.CentreM) ? EView::System : EView::Local;
}

FVector2D SpaceInstruments::GalaxyPoint(const ASpaceShip::FChart& Chart, const int32 Star)
{
	// The stars fitted into the map's two by two (with a margin), keeping their shape.
	if (!Chart.Stars.IsValidIndex(Star))
	{
		return FVector2D::ZeroVector;
	}
	FVector2D Lo(1.0e9, 1.0e9);
	FVector2D Hi(-1.0e9, -1.0e9);
	for (const ASpaceShip::FChartStar& Each : Chart.Stars)
	{
		Lo = FVector2D(FMath::Min(Lo.X, Each.At.X), FMath::Min(Lo.Y, Each.At.Y));
		Hi = FVector2D(FMath::Max(Hi.X, Each.At.X), FMath::Max(Hi.Y, Each.At.Y));
	}
	const FVector2D Mid = (Lo + Hi) * 0.5;
	const double Scale = FMath::Min(3.4 / FMath::Max(Hi.X - Lo.X, 1.0), 1.6 / FMath::Max(Hi.Y - Lo.Y, 1.0));
	return (Chart.Stars[Star].At - Mid) * Scale;
}

EView SpaceInstruments::MapViewFor(const int32 Place)
{
	return Place == FSpaceSystem::Moon || Place == FSpaceSystem::Station || Place == FSpaceSystem::Shoals || Place == FSpaceSystem::Tycho ? EView::Local
		: Place == FSpaceSystem::Outpost || Place == FSpaceSystem::Mark || Place == FSpaceSystem::Camp || Place == FSpaceSystem::Meridian ? EView::Surface
		: EView::System;
}

// --- the head-up display ----------------------------------------------------------------------

namespace
{
	// Bright cloud tops and the dark side of a world both need to leave the symbology legible.
	const FLinearColor FlightShade(0.002f, 0.016f, 0.024f, 0.82f);
	const FLinearColor FlightLabel(0.48f, 0.84f, 0.91f, 1.f);
	const FLinearColor FlightPath(0.50f, 1.0f, 0.68f, 1.f);
	const FLinearColor Manoeuvre(0.08f, 0.57f, 1.f, 0.95f);

	void FlightLine(const FP& Paint, const FVector2D& A, const FVector2D& B, const FLinearColor& Colour, const float Width = 1.5f)
	{
		Paint.Line(A, B, Fade(FlightShade, Colour.A * 0.87f), Width + 2.f);
		Paint.Line(A, B, Colour, Width);
	}

	bool PriorFlightHud()
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFlightHud"));
		return bPrior;
	}

	void FlightCue(const FP& Paint, const float X, const float Y, const float Width, const float Height, const float Alpha = 1.f)
	{
		if (!PriorFlightHud())
		{
			const float In = FMath::Min(Height*.24f, 12.f);
			SpaceHudArt::Shade(Paint, X+In*2.f, Y+In, Width-In*4.f, Height-In*2.f, .46f*Alpha, 56.f);
			return;
		}
		const float Feather = FMath::Min(48.f, Width * 0.12f);
		const FLinearColor Solid = Fade(FlightShade, Alpha);
		const FLinearColor Clear = Fade(FlightShade, 0.f);
		SpaceUi::Gradient(Paint, X, Y, Feather, Height, Clear, Solid, true);
		Paint.Rect(X + Feather, Y, Width - Feather * 2.f, Height, Solid);
		SpaceUi::Gradient(Paint, X + Width - Feather, Y, Feather, Height, Solid, Clear, true);
	}

	// The two chevrons bracket a flight-path demand. They use the live
	// lens, just like the velocity ring, so chase view and FOV changes do
	// not move the pilot's target relative to the sky or to the nose.
	void ReturnCue(const FP& Paint,const ASpaceShip& Ship,const FSpaceReturnChart& Chart,
		const float W,const float H,TFunctionRef<bool(const FVector&,FVector2D&)> Project)
	{
		using spaceflight::arrival::Advice;
		const auto& G = Chart.Guidance;
		const float CX = W*.5f;
		const FLinearColor Signal = Chart.Urgent() ? Amber : FlightPath;
		const bool bSuspend = G.Mode==Advice::LeaveCruise || G.Mode==Advice::Engines;
		const bool bTurn = G.Mode==Advice::Turn;
		const bool bAim = !bSuspend && !G.Vertical && (!G.Near || G.Mode==Advice::GoAround || G.Mode==Advice::Climb);
		const bool bWarning = Ship.GroundProfile().Live && Ship.GroundProfile().Warning!=spaceflight::profile::Alert::Clear;
		if (!bWarning)
		{
			const bool bReady = G.Mode==Advice::CallTower || G.Mode==Advice::Slot ||
				G.Mode==Advice::Survey || G.Mode==Advice::Hold;
			const FString Range = SpaceInstruments::Metres(G.RangeM);
			FString Demand;
			if (bSuspend || bReady) { Demand = Chart.Destination; }
			else if (bTurn)
			{
				Demand = FString::Printf(TEXT("%.0f   /   %.0f m/s"),FMath::Abs(FMath::RadiansToDegrees(G.HeadingRad)),G.TargetMps);
			}
			else if (G.Mode==Advice::Brake)
			{
				Demand = FString::Printf(TEXT("L ALT    /    %.0f m"),G.StopM);
			}
			else if (G.Near && !bAim)
			{
				const auto Ax = [](double M,const TCHAR* Neg,const TCHAR* Pos)
				{
					return FMath::Abs(M)<1. ? FString() : FString::Printf(TEXT("  %.0f%s"),FMath::Abs(M),M<0. ? Neg : Pos);
				};
				Demand = Ax(Chart.AlongM.X,TEXT("A"),TEXT("F")) + Ax(Chart.AlongM.Y,TEXT("L"),TEXT("R"))
					+ Ax(G.HoverM-G.HeightM,TEXT(" DOWN"),TEXT(" UP"));
			}
			else if (G.Vertical) { Demand = FString::Printf(TEXT("CTRL    /    %.0f m/s"),G.TargetMps); }
			else
			{
				Demand = FString::Printf(TEXT("%+.0f     AIM %.0f m/s"),FMath::RadiansToDegrees(G.PitchRad),G.TargetMps);
			}
			FlightCue(Paint,CX-338.f,103.f,676.f,34.f,.91f);
			const FString Mode = Chart.Instruction();
			const float Size = FMath::Min(19.f,19.f*216.f/FMath::Max(1.f,Paint.Measure(Mode,19.f,FP::Bold)));
			Paint.Text(Mode,CX-65.f,119.f-Size*.59f,Size,Signal,FP::Right,FP::Bold);
			Paint.Text(Range,CX,109.f,17.f,SpaceUi::Ink,FP::Centre,FP::Mono);
			const auto Font = bReady || bSuspend ? FP::Bold : FP::Mono;
			const float FontSize = FMath::Min(17.f,17.f*217.f/FMath::Max(1.f,Paint.Measure(Demand,17.f,Font)));
			Paint.Text(Demand,CX+64.f,119.f-FontSize*.59f,FontSize,FlightLabel,FP::Left,Font);
		}
		if (!bAim || Ship.LockedRaider() || bWarning) { return; }

		const double TurnDeg = FMath::RadiansToDegrees(G.HeadingRad);
		if (FMath::Abs(TurnDeg)>1.5)
		{
			const float X = CX+FMath::Clamp(static_cast<float>(TurnDeg*7.),-315.f,315.f);
			Caret(Paint,FVector2D(X,91.f),7.f,FMath::Abs(TurnDeg)<45. ? 180.f : TurnDeg>0. ? 90.f : -90.f,Signal);
		}

		FVector2D Demand;
		const FVector Aim(G.Aim.x,G.Aim.y,G.Aim.z);
		const bool bVisible = Project(Ship.GetActorLocation()+Aim*1.e7,Demand)
			&& Demand.X>69. && Demand.X<W-69. && Demand.Y>175. && Demand.Y<H*.68;
		if (bVisible)
		{
			for (double Side : {-1.,1.})
			{
				const FVector2D End = Demand+FVector2D(42.*Side,0.);
				for (double Sign : {-1.,1.})
				{
					FlightLine(Paint,End,End+FVector2D(10.*Side,Sign*9.),Signal,2.2f);
				}
			}
		}
		else if (!bTurn && FMath::Abs(TurnDeg)<26.)
		{
			const double D = Aim.Dot(Ship.GetActorUpVector())>0. ? -1. : 1.;
			const FVector2D Vertex(CX,H*.5+D*H*.15);
			FlightLine(Paint,Vertex,Vertex+FVector2D(-13.,-8.*D),Signal,2.f);
			FlightLine(Paint,Vertex,Vertex+FVector2D(13.,-8.*D),Signal,2.f);
		}
	}


	// Local vertical relative to the airframe. The index is pinned to
	// the projected nose, independent of head movement or chase roll.
	void BankScale(const FP& Paint, const FVector2D& Centre, const double Bank)
	{
		constexpr float Radius = 193.f;
		const auto Radial = [&](double Degrees, double R)
		{
			const double Angle = FMath::DegreesToRadians(Degrees);
			return Centre + FVector2D(FMath::Sin(Angle),-FMath::Cos(Angle))*R;
		};
		const FLinearColor Marks = Fade(Glass,.74f);
		Paint.Arc(Centre.X,Centre.Y,Radius,Fade(FlightShade,.42f),3.f,-60.f,60.f);
		Paint.Arc(Centre.X,Centre.Y,Radius,Fade(Glass,.42f),1.f,-60.f,60.f);
		for (int32 Angle=-60; Angle<=60; Angle+=15)
		{
			const double Tick = Angle==0 ? 13. : Angle%30==0 ? 9. : 4.;
			FlightLine(Paint, Radial(Angle,Radius), Radial(Angle,Radius+Tick), Marks);
		}
		const double Bearing = FMath::Clamp(Bank,-64.,64.);
		const FLinearColor Pointer = FMath::Abs(Bank)>72. ? Amber : FlightPath;
		Paint.Triangle(Radial(Bearing,Radius),Radial(Bearing-2.4,Radius-15.),Radial(Bearing+2.4,Radius-15.),FlightShade);
		Paint.Triangle(Radial(Bearing,Radius-2.),Radial(Bearing-1.69,Radius-13.),Radial(Bearing+1.69,Radius-13.),Pointer);
		const auto Label = Radial(Bearing,Radius+27.);
		const FString Text = FString::Printf(TEXT("%02d"),FMath::RoundToInt(FMath::Abs(Bank)));
		Paint.Text(Text,Label.X+1.f,Label.Y-8.f,15.f,FlightShade,FP::Centre,FP::Bold);
		Paint.Text(Text,Label.X,Label.Y-9.f,15.f,Pointer,FP::Centre,FP::Bold);
	}

	void TerrainWarning(const FP& Paint, const ASpaceShip& Ship, const double Bank, float W, float H,
		TFunctionRef<bool(const FVector&,FVector2D&)> Project)
	{
		using spaceflight::profile::Alert;
		const auto& Path = Ship.GroundProfile();
		const bool bRed = Path.Warning==Alert::PullUp;
		if (!Path.Live || Path.Warning==Alert::Clear || (!bRed && Ship.FlightCourse())) { return; }
		const FLinearColor Tint = bRed ? FLinearColor(1.f,.24f,.13f) : Amber;
		const float Centre = W*.5f;
		const float Top = 128.f;
		const TCHAR* Advice = !bRed ? TEXT("TERRAIN") : Ship.IsDecoupled() ? TEXT("BRAKE")
			: FMath::Abs(Bank)>78. ? TEXT("ROLL LEVEL") : TEXT("PULL UP");
		const bool bTracked = Path.UntilSec < spaceflight::profile::Inactive;
		const FString ClockText = bTracked ? FString::Printf(TEXT("%.1f s"),Path.UntilSec) : FString();
		FlightCue(Paint,Centre-158.f,Top,316.f,43.f,.9f);
		Paint.Rect(Centre-123.f,Top,246.f,2.f,Tint);
		Paint.Text(Advice,Centre-109.f,Top+7.f,21.f,Tint,FP::Left,FP::Bold,45);
		Paint.Text(ClockText,Centre+111.f,Top+7.f,21.f,SpaceUi::Ink,FP::Right,FP::Mono);
		FVector2D At;
		if (bTracked && Project(Ship.TerrainCrossingCm(),At) && At.X>40.f && At.X<W-40.f && At.Y>187.f && At.Y<H*.76f)
		{
			for (double Side : {-1.,1.})
			{
				const FVector2D Corner = At+FVector2D(17.*Side,0.);
				for (double Sign : {-1.,1.})
				{
					FlightLine(Paint, Corner, Corner+FVector2D(11.*Side,10.*Sign),Tint,2.4f);
				}
			}
			Paint.Disc(At.X,At.Y,3.5f,FlightShade);
			Paint.Disc(At.X,At.Y,2.1f,Tint);
		}
	}

	// Pad heading up. The hollow square is the berth and the caret the ship.
	// Keeping the same view on the console and HUD avoids a reversal on final.
	void PadScope(const FP& Paint, const FVector2D Centre, const float Radius, const double WidthM,
		const FVector& OffsetM, const double YawDeg, const FLinearColor& Tint)
	{
		const double Span = FMath::Max3(12., WidthM * .86, OffsetM.Size2D() * 1.25);
		const double PerM = Radius / Span;
		const float Half = FMath::Max(3.f, static_cast<float>(WidthM * PerM * .5));
		const auto Faint = Fade(Tint, .43f);
		Paint.Arc(Centre.X, Centre.Y, Radius, Faint, 1.5f);
		Paint.Frame(Centre.X - Half, Centre.Y - Half, Half * 2.f, Half * 2.f, Tint, 1.5f);
		Paint.Line(Centre.X - Radius, Centre.Y, Centre.X + Radius, Centre.Y, Faint, 1.f);
		Paint.Line(Centre.X, Centre.Y - Radius, Centre.X, Centre.Y + Radius, Faint, 1.f);
		Caret(Paint, Centre - FVector2D(0., Radius - 4.), 6.f, 0.f, Tint);
		const FVector2D Position = Centre + FVector2D(OffsetM.Y, -OffsetM.X) * PerM;
		Paint.Disc(Position.X, Position.Y, 10.f, FlightShade);
		Caret(Paint, Position, 10.f, static_cast<float>(YawDeg), SpaceUi::Ink);
	}

	void ApproachScope(const FP& Paint, const ASpaceShip& Ship, const ASpaceShip::FPad& Pad, const float W, const float H)
	{
		const spaceflight::landing::Reading Read = Ship.ReadPad(Pad);
		const bool bAuto = Ship.IsAutoLanding();
		const bool bManual = (Read.GearDown || Ship.IsGearGoingDown()) && Read.OffsetM() < 105.
			&& FMath::Abs(Read.PositionM.z) < 180. && Read.VelocityMps.z <= .1 && Read.DriftMps() < 42.;
		if (Ship.IsLanded() || (!bAuto && Ship.SlotSeconds() <= 0. && !bManual))
		{
			return;
		}
		// Leave the physical instrument and its own approach display clear.
		const float X = Ship.LockedRaider() ? 6.f : W - 454.f;
		const float Y = FMath::Clamp(H * .12f, 112.f, 164.f);
		const FLinearColor Ink = Read.Steady() ? SpaceUi::Green : Read.Aligned() ? Glass : Amber;
		FlightCue(Paint, X, Y, 450.f, 146.f, .97f);
		PadScope(Paint, FVector2D(X + 92.f, Y + 73.f), 56.f, Pad.SizeM,
			FVector(Read.PositionM.x, Read.PositionM.y, Read.PositionM.z), FMath::RadiansToDegrees(Read.YawRad), Ink);
		const float Left = X + 170.f;
		const float Right = X + 401.f;
		const double Yaw = FMath::RadiansToDegrees(Read.YawRad);
		const FString Align = FMath::Abs(Yaw) < .5 ? TEXT("ON AXIS")
			: FString::Printf(TEXT("%.0f  %s"), FMath::Abs(Yaw), Yaw < 0. ? TEXT("RIGHT") : TEXT("LEFT"));
		const FString Place = Pad.Callsign().ToUpper();
		const float Scale = FMath::Min(1.f, (Right - Left) / FMath::Max(1.f, Paint.Measure(Place, 16.f, FP::Bold)));
		Paint.Text(Place, Left, Y + 14.f, 16.f * Scale, SpaceUi::Ink, FP::Left, FP::Bold);
		SpaceUi::Label(Paint, Ship.ApproachStage(), Left, Y + 40.f, 12.f, Ink);
		if (!bAuto && Ship.SlotSeconds() > 0.)
		{
			Paint.Text(FString::Printf(TEXT("%.0f s"), Ship.SlotSeconds()), Right, Y + 37.f, 15.f, Ink, FP::Right, FP::Mono);
		}
		Paint.Rect(Left, Y + 60.f, Right - Left, 1.f, Fade(Ink, .55f));
		const auto FieldRow = [&](const float Top, const TCHAR* Caption, const FString& Value)
		{
			SpaceUi::Label(Paint, Caption, Left, Top + 3.f, 12.f, FlightLabel);
			Paint.Text(Value, Right, Top, 16.f, SpaceUi::Ink, FP::Right, FP::Mono);
		};
		FieldRow(Y + 66.f, TEXT("OFFSET"), FString::Printf(TEXT("%.1f m"), Read.OffsetM()));
		FieldRow(Y + 89.f, TEXT("DRIFT"), FString::Printf(TEXT("%.1f m/s"), Read.DriftMps()));
		FieldRow(Y + 112.f, TEXT("ALIGN"), Align);
	}

	const TCHAR* FieldCallout(const spaceflight::field::Status Condition)
	{
		using Status = spaceflight::field::Status;
		switch (Condition)
		{
		case Status::Clear:   return TEXT("READY");
		case Status::Water:   return TEXT("WATER");
		case Status::Slope:   return TEXT("TOO STEEP");
		case Status::Rock:    return TEXT("OBSTACLE");
		case Status::RampGap: return TEXT("RAMP GAP");
		case Status::Broken:  return TEXT("UNEVEN");
		case Status::Drift:   return TEXT("DRIFT");
		case Status::Sink:    return TEXT("SINK");
		case Status::Gear:    return TEXT("GEAR");
		case Status::Level:   return TEXT("LEVEL");
		case Status::Down:    return TEXT("DOWN");
		}
		return TEXT("");
	}

	void MouseDemand(const FP& Paint,const spaceflight::MouseStick& Stick,const FVector2D& Nose)
	{
		if (!Stick.Active) { return; }
		// Keep the centre clear. A small amber handle moves inside four
		// ticks. The green flight-path vector remains independent.
		constexpr double Rim = 101.;
		const FVector2D Offset(Stick.X,-Stick.Y);
		const double Radius = Offset.Size();
		const auto Marks = Fade(Amber,Radius>.88 ? .93f : .61f);
		for (const FVector2D Axis : {FVector2D(1.,0.),FVector2D(0.,1.),FVector2D(-1.,0.),FVector2D(0.,-1.)})
		{
			FlightLine(Paint,Nose+Axis*Rim,Nose+Axis*(Rim+7.),Marks,1.55f);
		}
		if (Radius<=spaceflight::MouseStick::DeadZone) { return; }
		const FVector2D Handle=Nose+Offset*Rim;
		const FVector2D Direction=Offset/Radius;
		for (double Along=36.; Along+14.<Radius*Rim; Along+=12.)
		{
			FlightLine(Paint,Nose+Direction*Along,Nose+Direction*(Along+5.),Marks,1.35f);
		}
		Paint.Disc(Handle.X,Handle.Y,6.2f,FlightShade);
		Paint.Arc(Handle.X,Handle.Y,4.7f,Amber,2.2f);
	}

	void HoverCompass(const FP& Paint,const ASpaceShip& Ship,float X,float Y)
	{
		const auto& Flight=Ship.Handling();
		const auto View=Ship.HoverCue();
		const FVector2D Centre(X+35.,Y+112.);
		const auto Point = [&Flight,&Centre](const planet::Vec3d& Velocity)
		{
			const FVector2D Unit(Velocity.y,-Velocity.x);
			return Centre+Unit*(30./FMath::Max3(Unit.Size(),Flight.HoverLimitMps,.01));
		};
		const FVector2D Demand=Point(Flight.HoverCommandMps);
		const FVector2D Motion=Point(View.VelocityMps);
		Paint.Arc(Centre.X,Centre.Y,30.f,GlassDim,1.4f);
		Paint.Line(Centre.X-30.,Centre.Y,Centre.X+30.,Centre.Y,GlassFaint);
		Paint.Line(Centre.X,Centre.Y-30.,Centre.X,Centre.Y+30.,GlassFaint);
		Paint.Line(Centre.X,Centre.Y,Motion.X,Motion.Y,SpaceUi::Green,2.f);
		Paint.Arc(Demand.X,Demand.Y,5.8f,Glass,2.f);
		Paint.Disc(Motion.X,Motion.Y,3.4f,SpaceUi::Green);
		SpaceUi::Label(Paint, View.Touchdown ? TEXT("TOUCH IN") : TEXT("TRIM LIMIT"), X+80.f,Y+84.f,12.f,FlightLabel);
		const FString Read = View.Touchdown ? FString::Printf(TEXT("%.1f s"),View.Seconds)
			: FString::Printf(TEXT("%.1f m/s"),Flight.HoverLimitMps);
		Paint.Text(Read,X+192.f,Y+104.f,20.f,Glass,FP::Right,FP::Mono);
	}

#include "SpaceWyvernSight.inl"

	void FlightReadouts(const FP& Paint, const ASpaceShip& Ship, const float CX, const float CY, const double Altitude,
		const bool bNearHome, const FVector& Up)
	{
		if (OpenView(Ship))
		{
			WindshieldReadouts(Paint,Ship,CX,CY,Altitude,bNearHome,Up);
			return;
		}
		// These sit either side of the flight path, clear of the near edge of the wings in chase view.
		const spaceflight::State& Flight = Ship.Handling();
		const float Side = FMath::Min(CX * 0.41f, 375.f);
		const float Y = CY - 90.f - 42.f * Ship.ShipViewBlendAlpha();
		constexpr float Wide = 192.f;
		const float L = CX - Side - Wide;
		const float R = CX + Side;
		const auto Scale = [&Paint, Y](const float Edge, const float Sign, const FLinearColor& Tint)
		{
			const float Far = Edge + Sign * (Wide + 30.f);
			SpaceUi::Gradient(Paint, FMath::Min(Edge, Far), Y, FMath::Abs(Far - Edge), 158.f,
				Fade(FlightShade, Sign > 0.f ? 1.f : 0.76f), Fade(FlightShade, Sign < 0.f ? 1.f : 0.76f), true);
			SpaceUi::Gradient(Paint, FMath::Min(Far, Far + Sign * 32.f), Y, 32.f, 158.f,
				Fade(FlightShade, Sign > 0.f ? 0.76f : 0.f), Fade(FlightShade, Sign > 0.f ? 0.f : 0.76f), true);
			Paint.Rect(Edge - 1.f, Y, 2.f, 158.f, Fade(Tint, 0.55f));
			Paint.Rect(Edge - 1.f, Y + 32.f, 2.f, 39.f, Tint);
			Paint.Triangle({Edge, Y + 43.f}, {Edge, Y + 59.f}, {Edge - Sign * 8.f, Y + 51.f}, Tint);
			Paint.Line(Edge, Y, Edge + Sign * 18.f, Y, Tint);
			Paint.Line(Edge, Y + 158.f, Edge + Sign * 18.f, Y + 158.f, Tint);
		};
		const auto Value = [&Paint, Y](const FString& Words, const float X, const FP::EAlign Align)
		{
			const float Width = Paint.Measure(Words, 35.f, FP::Mono);
			Paint.Text(Words, X, Y + 30.f, Width > Wide ? 35.f * Wide / Width : 35.f, SpaceUi::Ink, Align, FP::Mono);
		};
		const bool bHeld = Flight.HoldMps > 0.0;
		const bool bBraking = Flight.Braking;
		const bool bDrift = Ship.IsDecoupled() && !Ship.IsAutoLanding() && !Ship.IsCruising() && !bBraking;
		const bool bCruise = Ship.IsCruising();
		const bool bHover = Flight.Precision && !Ship.IsLanded();
		const FLinearColor Drive = bHover ? SpaceUi::Green : bDrift || bCruise || bBraking ? Amber : Flight.Flaring ? SpaceUi::Green : Glass;
		Scale(L + Wide + 16.f, -1.f, Drive);
		const TCHAR* Mode = Ship.IsAutoLanding() ? TEXT("AUTO LAND") : bCruise ? TEXT("CRUISE") : bHover ? TEXT("HOVER") : bBraking ? TEXT("BRAKE")
			: bDrift ? TEXT("DRIFT") : Flight.Flaring ? TEXT("FLARE") : bHeld ? TEXT("HOLD") : TEXT("ASSIST");
		SpaceUi::Label(Paint, Mode, L, Y + 10.f, 14.f, Drive);
		const FString Throttle = bHeld ? SpaceInstruments::Speed(Flight.HoldMps)
			: bCruise ? FString::Printf(TEXT("%.0f%%"), Ship.CruiseThrottle() * 100.0)
			: FString::Printf(TEXT("LIM %.0f%%"), Flight.Governor * 100.0);
		Paint.Text(Throttle, L + Wide, Y + 9.f, 16.f, FlightLabel, FP::Right, FP::Mono);
		Value(bHover ? FString::Printf(TEXT("%.1f m/s"),Ship.SpeedMps()) : SpaceInstruments::Speed(Ship.SpeedMps()), L + Wide, FP::Right);
		const bool bShowTrim = bHover && Ship.HostileRangeM()>=1500. && Ship.HullLevel()>.31;
		if (bShowTrim) { HoverCompass(Paint,Ship,L,Y); }
		else if (bCruise)
		{
			SpaceUi::Meter(Paint, L, Y + 77.f, Wide, 6.f, Ship.CruiseThrottle(), Amber, 12);
		}
		else
		{
			// The blue band is where the helm turns fastest. The notch follows the wheel.
			const double Fraction = Ship.SpeedMps() / FMath::Max(Ship.TopSpeedMps(), 1.0);
			SpaceUi::Meter(Paint, L, Y + 77.f, Wide, 5.f, Fraction, Fraction > 1.02 ? Amber : Glass, 1);
			Paint.Rect(L + 0.48f * Wide, Y + 75.f, 0.14f * Wide, 9.f, Manoeuvre);
			const float Limit = L + Wide * static_cast<float>(Flight.Governor);
			const float Current = L + Wide * static_cast<float>(FMath::Clamp(Fraction, 0.0, 1.0));
			Paint.Rect(Current - 1.5f, Y + 73.f, 3.f, 13.f, SpaceUi::Ink);
			Paint.Triangle({Limit, Y + 83.f}, {Limit + 5.f, Y + 90.f}, {Limit - 5.f, Y + 90.f}, Amber);
		}
		const auto Resource = [&Paint, L, Y](const TCHAR* Name, const int32 Row, const double Share, const FLinearColor& Tint)
		{
			const float Top = Y + 92.f + 19.f * Row;
			SpaceUi::Label(Paint, Name, L, Top, 12.f, FlightLabel);
			SpaceUi::Meter(Paint, L + 72.f, Top + 5.f, Wide - 72.f, 6.f, Share, Tint, 10);
		};
		if (!bShowTrim)
		{
			const bool bRapid = Ship.CoolingLoop().Rapid;
			Resource(Flight.Exhausted ? TEXT("COOL") : bRapid ? TEXT("RAPID") : TEXT("BOOST"), 0, Flight.Reserve,
				Flight.Exhausted || Flight.Boost > 0.1 ? Amber : bRapid ? SpaceUi::Green : Manoeuvre);
			Resource(TEXT("SHIELD"), 1, Ship.Shield(), Glass);
			Resource(TEXT("HULL"), 2, Ship.HullLevel(), SpaceUi::Health(Ship.HullLevel()));
		}

		const bool bHeight = bNearHome || Altitude < Ship.ClearanceM() * 1.5;
		const bool bLanded = Ship.IsLanded();
		const bool bApproach = !bLanded && Ship.HasMovingGear() && Ship.IsGearGoingDown() && Ship.LandingGapM() < 120.0;
		const double Climb = FVector::DotProduct(Ship.Velocity(), bApproach && !bNearHome ? Ship.GetActorUpVector() : Up) * 0.01;
		const bool bFastDescent = !bLanded && !Ship.IsAutoLanding() && Climb < -8.0 && Ship.LandingGapM() < -Climb * 2.0;
		const FLinearColor Vertical = bFastDescent ? Amber : Glass;
		Scale(R - 16.f, 1.f, Vertical);
		SpaceUi::Label(Paint, bApproach ? TEXT("GEAR AGL") : bHeight ? TEXT("ALTITUDE") : TEXT("CLEARANCE"), R, Y + 10.f, 14.f, Vertical);
		const TCHAR* Air = Flight.Density < 0.002 ? TEXT("SPACE") : Flight.Density < 0.18 ? TEXT("THIN AIR")
			: Flight.Wing > 0.5 ? TEXT("WING") : TEXT("ATMO");
		SpaceUi::Label(Paint, Air, R + Wide, Y + 10.f, 13.f, FlightLabel, FP::Right);
		const double RangeM = bApproach ? Ship.LandingGapM() : bHeight ? Altitude : Ship.ClearanceM();
		Value(bLanded ? FString(TEXT("LANDED")) : bApproach && RangeM < 10.0 ? FString::Printf(TEXT("%.1f m"), RangeM)
			: SpaceInstruments::Metres(RangeM), R, FP::Left);
		if (!bLanded)
		{
			const FString Rate = bHover ? FString::Printf(TEXT("%+.1f m/s"),FMath::Abs(Climb)<.05 ? 0. : Climb)
				: (FMath::Abs(Climb) < 0.5 ? FString() : Climb < 0.0 ? FString(TEXT("-")) : FString(TEXT("+")))
				+ SpaceInstruments::Speed(FMath::Abs(Climb));
			SpaceUi::Label(Paint, bFastDescent ? TEXT("SINK") : TEXT("VERT"), R, Y + 72.f, 13.f, Vertical);
			Paint.Text(Rate, R + Wide, Y + 69.f, 17.f, Vertical, FP::Right, FP::Mono);
			const float Centre = R + Wide * 0.5f;
			Paint.Rect(R, Y + 94.f, Wide, 2.f, Fade(Glass, 0.29f));
			const float Rise = static_cast<float>(FMath::Clamp(Climb / 40.0, -1.0, 1.0)) * Wide * 0.5f;
			Paint.Rect(FMath::Min(Centre, Centre + Rise), Y + 93.f, FMath::Abs(Rise), 4.f, Vertical);
			Paint.Rect(Centre - 1.f, Y + 91.f, 2.f, 8.f, SpaceUi::Ink);
			const double Wind = planet::length(Flight.WindMps);
			const auto& Edge = Ship.LeadingEdge();
			const auto& SiteMap = Ship.LandingSurvey();
			if (SiteMap.Live && !Ship.IsDark())
			{
				const FLinearColor Tint = SiteMap.Message == spaceflight::field::Status::Clear ? FlightPath : Amber;
				SpaceUi::Label(Paint,TEXT("FIELD"),R,Y+132.f,12.f,FlightLabel);
				Paint.Text(FieldCallout(SiteMap.Message),R+Wide,Y+128.f,16.f,Tint,FP::Right,FP::Bold);
			}
			else if (Edge.Visible() && !Ship.IsDark() && Ship.HostileRangeM() >= 20000.)
			{
				const bool bCooling = Edge.Sheath<.026 && Edge.Skin>.08;
				const FLinearColor Tint = bCooling ? Glass : Amber;
				SpaceUi::Label(Paint,bCooling ? TEXT("COOLING") : TEXT("SKIN"),R,Y+132.f,12.f,Tint);
				SpaceUi::Meter(Paint,R+71.f,Y+136.f,Wide-127.f,5.f,Edge.Skin,Tint,8);
				Paint.Text(FString::Printf(TEXT("%.0f%%"),Edge.Skin*100.),R+Wide,Y+128.f,16.f,Tint,FP::Right,FP::Mono);
			}
			else if (Wind >= .6 && !Ship.IsDark() && Ship.HostileRangeM() >= 20000.0)
			{
				const FLinearColor AirColor = Wind > 18. || Flight.Turbulence > .65 ? Amber : FlightLabel;
				const double Angle = FMath::Atan2(Flight.WindMps.y, Flight.WindMps.x);
				SpaceUi::Label(Paint, TEXT("WIND"), R, Y + 132.f, 12.f, FlightLabel);
				Caret(Paint, FVector2D(R + 66.f, Y + 138.f), 7.f, static_cast<float>(FMath::RadiansToDegrees(Angle)), AirColor);
				Paint.Text(FString::Printf(TEXT("%.0f m/s"), Wind), R + Wide, Y + 128.f, 16.f, AirColor, FP::Right, FP::Mono);
			}
			else
			{
				const double SeenKm = Ship.SeenAtM() / 1000.0;
				SpaceUi::Label(Paint, Ship.IsDark() ? TEXT("DARK") : TEXT("SEEN AT"), R, Y + 132.f, 12.f, FlightLabel);
				Paint.Text(FString::Printf(TEXT("%.0f km"), SeenKm), R + Wide, Y + 128.f, 16.f,
					SeenKm > 45.0 ? Amber : FlightLabel, FP::Right, FP::Mono);
			}
		}
		else
		{
			const bool bWaiting = Ship.NavigatorInTransit();
			SpaceUi::Label(Paint, bWaiting ? Ship.NavigatorStatus() : TEXT("SPACE   LIFT OFF"),
				R, Y + 73.f, 14.f, bWaiting ? Amber : Glass);
			Paint.Rect(R, Y + 96.f, Wide, 1.f, Fade(Glass, 0.35f));
			SpaceUi::Label(Paint, Ship.NavigatorInAisle() ? TEXT("AISLE OCCUPIED") : TEXT("F   LEAVE SEAT"),
				R, Y + 132.f, 12.f, FlightLabel);
		}
		const bool bGearAlert = !bLanded && Ship.LandingGapM() < 60.0 && !Ship.IsGearDown();
		const TCHAR* Gear = !Ship.HasMovingGear() ? TEXT("") : Ship.IsGearDown() ? TEXT("GEAR DN") : Ship.IsGearUp() ? TEXT("GEAR UP")
			: Ship.IsGearGoingDown() ? TEXT("EXTEND") : TEXT("RETRACT");
		const TCHAR* Ramp = !Ship.HasRampDoor() ? TEXT("") : Ship.IsRampShut() ? TEXT("SEALED") : Ship.IsRampOpen() ? TEXT("OPEN")
			: Ship.IsRampGoingOpen() ? TEXT("OPENING") : TEXT("CLOSING");
		SpaceUi::Label(Paint, Gear, R, Y + 109.f, 12.f, bGearAlert ? Amber : FlightLabel);
		if (Ship.HasRampDoor())
		{
			SpaceUi::Label(Paint, FString(TEXT("RAMP ")) + Ramp, R + Wide, Y + 109.f, 12.f, Ship.IsRampShut() || bLanded ? FlightLabel : Amber, FP::Right);
		}
	}

	// A short strip on the pilot's centreline. Reserve the same space
	// above the compass on both generations of the windscreen.
	float HeaderWidth(const ASpaceShip& Ship, const float W, const float ViewDegrees)
	{
		if (Ship.IsThirdPersonCamera() || !Ship.HasWindowControls()) { return 0.f; }
		const float Slope = FMath::Tan(FMath::DegreesToRadians(.5f*ViewDegrees));
		return FMath::Min(558.f,W*.209f/FMath::Clamp(Slope,.73f,1.36f));
	}

	bool AtPortDesk(const ASpaceShip& Ship)
	{
		const ASpaceShip::FPad* Dock = Ship.IsLanded() ? Ship.PadInReach() : nullptr;
		return Dock && FVector::Distance(Ship.GetActorLocation(), Dock->CentreCm) < Dock->SizeM * 75. && Ship.DepartureSeconds() <= 0.;
	}

	// Key hints are for the moment something new becomes possible. They show for a few
	// seconds whenever the set of them changes, then leave the view to the pilot.
	struct FHintRow
	{
		struct FSeen { uint32 Set = 0; double Since = -100.; };
		FSeen& Seen;
		double Now;
		uint32 Set = 1;
		float Alpha = 1.f;

		FHintRow(FSeen& InSeen, const ASpaceShip& Ship) : Seen(InSeen), Now(Ship.GetWorld() ? Ship.GetWorld()->GetTimeSeconds() : 0.)
		{
			static const bool bAlways = FParse::Param(FCommandLine::Get(), TEXT("PriorFlightHints"));
			if (Now < Seen.Since) { Seen.Since = Now; }
			// Without power the way out has to stay in sight.
			if (bAlways || !Ship.IsPowerPlantOnline() || !Ship.IsEnginesOnline() || Ship.RemindFlightHints()) { return; }
			Alpha = 1.f - static_cast<float>(FMath::SmoothStep(6., 7.2, Now - Seen.Since));
		}
		void Count(const TCHAR* Button, const TCHAR* Action) { Set = HashCombine(Set, HashCombine(GetTypeHash(FStringView(Button)), GetTypeHash(FStringView(Action)))); }
		~FHintRow() { if (Set != Seen.Set) { Seen.Set = Set; Seen.Since = Now; } }
	};

	// The same keys as on foot: a small cap and a word on the view itself, nothing boxed.
	struct FHintArt
	{
		static constexpr float Cap = 22.f, Word = 17.f, Between = 8.f, After = 26.f, Line = 38.f;
		static FString Said(const TCHAR* Label) { FString Out(Label); if (!Out.IsEmpty()) { Out[0] = FChar::ToUpper(Out[0]); } return Out; }
		static float KeyWide(const FP& Paint, const FString& Button)
		{
			return FMath::Max(Cap, Paint.Measure(Button, Cap*(Button.Len() > 1 ? .58f : .70f), FP::Bold)+Cap*.56f);
		}
		static float Wide(const FP& Paint, const TCHAR* Button, const TCHAR* Label)
		{
			return KeyWide(Paint, Button)+Between+Paint.Measure(Said(Label), Word, FP::Medium);
		}
		static void Draw(const FP& Paint, const TCHAR* Button, const TCHAR* Label, const float X, const float Alpha)
		{
			const FString Text = Said(Label);
			const float Key = KeyWide(Paint, Button);
			SpaceHudArt::Shade(Paint, X, Line-Cap*.5f, Key+Between+Paint.Measure(Text, Word, FP::Medium), Cap, .26f*Alpha, 52.f);
			SpaceHudArt::Cap(Paint, Button, X, Line, Cap, .92f*Alpha);
			SpaceHudArt::Words(Paint, Text, X+Key+Between, Line-Word*.60f, Word, Fade(SpaceUi::Ink, Alpha));
		}
	};

	void HeaderKeys(const FP& Paint, const ASpaceShip& Ship, const float W, const float Strip)
	{
		static FHintRow::FSeen Seen;
		FHintRow Row(Seen, Ship);
		// Standing on a pad there is no compass to leave room for, and every key for the ground is wanted at once.
		const bool bParked = Ship.IsLanded() && ClearWindscreen(Ship);
		const float Width = bParked ? FMath::Min(W*.56f, 960.f) : Strip;
		const int32 Most = bParked ? 5 : 4;
		// Priority order is intentional. The first action must still fit
		// on a narrow view, during boost or with a wide-angle lens.
		struct FHint { const TCHAR* Key; const TCHAR* Label; float Wide; };
		FHint Hints[5];
		int32 Count = 0;
		float Total = 0.f;
		const auto Add = [&](const TCHAR* Button, const TCHAR* Label)
		{
			if (Count>=Most) { return; }
			const float Wide = FHintArt::Wide(Paint, Button, Label), Gap = Count ? FHintArt::After : 0.f;
			if (Total+Gap+Wide>Width) { return; }
			Hints[Count++] = {Button,Label,Wide};
			Total += Gap+Wide;
		};
		const auto* Route = Ship.SurfaceRoute();
		const bool bOnline = Ship.IsPowerPlantOnline() && Ship.IsEnginesOnline();
		const bool bNavigator = Ship.NavigatorPerson()!=INDEX_NONE;
		const bool bTips = Ship.ShowsFlightHints();
		if (!bOnline) { Add(TEXT("P"),TEXT("restart power")); }
		else if (Ship.IsAutoLanding()) { Add(TEXT("L"),TEXT("take control")); }
		if (Ship.RemindFlightHints()) { Add(TEXT("/"), bTips ? TEXT("hide hints") : TEXT("restore hints")); }
		if (bTips)
		{
			if (Ship.IsLanded())
			{
				if (bOnline && !Ship.NavigatorInTransit()) { Add(TEXT("Space"),TEXT("lift")); }
				if (bParked && !Ship.NavigatorInTransit()) { Add(TEXT("F"),TEXT("leave seat")); }
				if (bParked && AtPortDesk(Ship)) { Add(TEXT("Enter"),TEXT("port services")); }
				if (bNavigator) { Add(TEXT("Comma"),TEXT("P02")); }
				Add(TEXT("RMB"),TEXT("instruments"));
				if (!Ship.NavigatorInTransit()) { Add(TEXT("K"),Ship.IsRampGoingOpen() ? TEXT("close ramp") : TEXT("ramp")); }
				Add(TEXT("V"),TEXT("chase"));
			}
			else if (Ship.IsAutoLanding()) { Add(TEXT("Alt"),TEXT("brake")); }
			else if (Ship.FlightCourse())
			{
				Add(TEXT("Q E"),TEXT("bank"));
				Add(TEXT("Alt"),TEXT("brake"));
				Add(TEXT("NAV"),TEXT("retry / exit"));
				Add(TEXT("MMB"),TEXT("speed"));
			}
			else if (Route && Route->Live())
			{
				const auto& Guide = Route->Chart.Guidance;
				if (Guide.Radio) { Add(TEXT("COM"),Guide.Cleared ? TEXT("land") : TEXT("clearance")); }
				if (Ship.IsCruising()) { Add(TEXT("C"),TEXT("end cruise")); }
				else if (Guide.Vertical || Guide.Near)
				{
					Add(TEXT("Space Ctrl"),TEXT("height"));
					Add(TEXT("Alt"),TEXT("hover"));
					Add(TEXT("G"),TEXT("gear"));
				}
				else { Add(TEXT("Alt"),TEXT("brake")); }
				Add(TEXT("NAV"),TEXT("end return"));
				if (Ship.IsDecoupled()) { Add(TEXT("Z"),TEXT("assist")); }
			}
			else if (!Ship.IsCruising() && (Ship.SlotSeconds()>0. || (Ship.IsGearGoingDown() && Ship.AltitudeM()<180.)))
			{
				if (Ship.LandingPad()) { Add(TEXT("L"),TEXT("land")); }
				Add(TEXT("Ctrl"),TEXT("descend"));
				Add(TEXT("G"),Ship.IsGearGoingDown() ? TEXT("gear up") : TEXT("gear down"));
				Add(TEXT("Alt"),Ship.IsGearDown() && !Ship.IsDecoupled() ? TEXT("hover") : TEXT("brake"));
				Add(TEXT("V"),TEXT("chase"));
			}
			else
			{
				const bool bOrbit = Ship.Handling().Density<.015;
				if (Ship.IsCruising()) { Add(TEXT("C"),TEXT("end cruise")); }
				else
				{
					Add(TEXT("Alt"),TEXT("brake"));
					if (Ship.IsDecoupled()) { Add(TEXT("Z"),TEXT("assist")); }
					if (Ship.Steering().Latched) { Add(TEXT("M4"),TEXT("centre")); }
					if (Ship.Handling().HoldMps>0.) { Add(TEXT("MMB"),TEXT("release")); }
				}
				if (Ship.LockedRaider()) { Add(TEXT("R"),TEXT("next ship")); }
				if (bOrbit && Route && Route->Available()) { Add(TEXT("RMB"),TEXT("NAV return")); }
				if (!Ship.IsCruising())
				{
					if (bOrbit) { Add(TEXT("C"),TEXT("cruise")); }
					else { Add(TEXT("Q E"),TEXT("bank")); }
				}
				if (bOrbit && Ship.HasDestination()) { Add(TEXT("J"),TEXT("jump")); }
				if (bNavigator) { Add(TEXT("Comma"),TEXT("P02")); }
				Add(TEXT("V"),TEXT("chase"));
				Add(TEXT("M"),TEXT("map"));
			}
		}
		for (int32 I=0; I<Count; ++I) { Row.Count(Hints[I].Key, Hints[I].Label); }
		if (Row.Alpha <= .01f) { return; }
		float X = (W-Total)*.5f;
		for (int32 I=0; I<Count; ++I)
		{
			FHintArt::Draw(Paint, Hints[I].Key, Hints[I].Label, X, Row.Alpha);
			X += Hints[I].Wide+FHintArt::After;
		}
	}

	void HelmKeys(const FP& Paint, const ASpaceShip& Ship, const float W, const float Header)
	{
		if (Header>0.f || !Ship.ShowsFlightHints())
		{
			HeaderKeys(Paint,Ship,W,Header>0.f ? Header : 456.f);
			return;
		}
		// Contextual hints share a width budget with the wallet. The full list lives in the pause menu.
		float X = 40.f;
		int32 Shown = 0;
		static FHintRow::FSeen Seen;
		FHintRow Row(Seen, Ship);
		const auto Key = [&Paint, &X, &Row, &Shown, W](const TCHAR* Button, const TCHAR* Action)
		{
			Row.Count(Button, Action);
			if (Row.Alpha <= .01f) { return; }
			// The first ones matter most; the rest are in the pause menu.
			const float Span = FHintArt::Wide(Paint, Button, Action);
			if (Shown >= 6 || X + Span > W - 310.f)
			{
				return;
			}
			++Shown;
			FHintArt::Draw(Paint, Button, Action, X, Row.Alpha);
			X += Span + FHintArt::After;
		};
		Key(TEXT("V"), Ship.IsThirdPersonCamera() ? TEXT("cockpit") : TEXT("chase"));
		if (Ship.Steering().Latched)
		{
			Key(TEXT("\\"),TEXT("direct"));
			Key(TEXT("M4"),TEXT("centre"));
		}
		else if (!Ship.IsLanded() && !Ship.IsAutoLanding())
		{
			Key(TEXT("M4"),Ship.Steering().Active ? TEXT("release") : TEXT("hold stick"));
		}
		if (Ship.FlightCourse())
		{
			Key(TEXT("Q / E"), TEXT("bank"));
			Key(TEXT("MMB"), TEXT("hold speed"));
			Key(TEXT("Alt"), TEXT("brake"));
			Key(TEXT("NAV"), TEXT("retry / exit"));
			return;
		}
		if (!Ship.IsPowerPlantOnline() || !Ship.IsEnginesOnline())
		{
			Key(TEXT("P"), TEXT("restart power"));
		}
		const auto* Return = Ship.SurfaceRoute();
		if (!Ship.IsThirdPersonCamera() && Ship.CockpitMfdCount() > 0)
		{
			const bool bSuggest = Return && Return->Available() && !Return->bActive && !Ship.IsAutoLanding()
				&& !Ship.IsLanded() && Ship.Handling().Density<.05;
			Key(TEXT("RMB"), bSuggest ? TEXT("NAV return") : TEXT("instruments"));
			if (Ship.NavigatorPerson()!=INDEX_NONE) { Key(TEXT("Comma"),TEXT("view P02")); }
		}
		if (Ship.IsAutoLanding())
		{
			Key(TEXT("L"), TEXT("take control"));
			Key(TEXT("Alt"), TEXT("brake"));
			return;
		}
		if (Return && Return->Live())
		{
			const auto& Guide = Return->Chart.Guidance;
			Key(TEXT("NAV"),TEXT("end return"));
			Key(TEXT("Alt"),TEXT("brake"));
			if (Ship.IsCruising()) { Key(TEXT("C"),TEXT("end cruise")); }
			else if (Guide.Near || Guide.Vertical)
			{
				Key(TEXT("Space / Ctrl"),TEXT("height"));
				Key(TEXT("WASD"),TEXT("move"));
				if (Ship.HasMovingGear()) { Key(TEXT("G"),TEXT("gear")); }
			}
			else
			{
				Key(TEXT("Wheel"),TEXT("limit"));
				Key(TEXT("Q / E"),TEXT("bank"));
			}
			if (Guide.Radio) { Key(TEXT("COM"),Guide.Cleared ? TEXT("land") : TEXT("clearance")); }
			else if (Ship.IsDecoupled()) { Key(TEXT("Z"),TEXT("assist")); }
			return;
		}
		Key(TEXT("M"), TEXT("map"));
		if (Ship.IsLanded())
		{
			const bool bWaiting = Ship.NavigatorInTransit();
			if (!bWaiting) { Key(TEXT("Space"), TEXT("lift")); }
			if (AtPortDesk(Ship)) { Key(TEXT("Enter"), TEXT("port services")); }
			if (Ship.HasRampDoor() && !bWaiting)
			{
				Key(TEXT("K"), Ship.IsRampGoingOpen() ? TEXT("close ramp") : TEXT("open ramp"));
			}
			Key(TEXT("N"), TEXT("lights"));
			Key(TEXT("I"), TEXT("ship"));
			Key(TEXT("T"), TEXT("next place"));
			if (Ship.IsThirdPersonCamera())
			{
				Key(TEXT("RMB"), TEXT("orbit camera"));
			}
			return;
		}
		if (Ship.bFleetBattle)
		{
			Key(TEXT("U"), TEXT("battle map"));
		}
		if (!Ship.OrdersHint.IsEmpty())
		{
			Key(TEXT("O"), *Ship.OrdersHint);
		}
		if (Ship.Class().DeckBays.Num() > 0)
		{
			Key(TEXT("H"), TEXT("fighters"));
		}
		if (Ship.LockedRaider())
		{
			Key(TEXT("R"), TEXT("next ship"));
		}
		Key(TEXT("Alt"), TEXT("brake"));
		if (!Ship.IsCruising())
		{
			if (Ship.SlotSeconds() > 0. || (Ship.IsGearGoingDown() && Ship.AltitudeM() < 180.))
			{
				Key(TEXT("Ctrl"), TEXT("descend"));
				if (Ship.HasMovingGear())
				{
					Key(TEXT("G"), Ship.IsGearGoingDown() ? TEXT("gear up") : TEXT("gear down"));
				}
				if (Ship.LandingPad())
				{
					Key(TEXT("L"), TEXT("autoland"));
				}
				return;
			}
			Key(TEXT("Wheel"), TEXT("limit"));
			if (!Ship.IsDecoupled())
			{
				Key(TEXT("MMB"), Ship.Handling().HoldMps > 0.0 ? TEXT("release") : TEXT("hold speed"));
			}
			Key(TEXT("Z"), Ship.IsDecoupled() ? TEXT("assist") : TEXT("drift"));
			Key(TEXT("Shift"), TEXT("boost"));
			if (Ship.LandingPad())
			{
				Key(TEXT("L"), TEXT("land"));
			}
		}
		if (Ship.IsCruising() || Ship.Handling().Density < .015)
		{
			Key(TEXT("C"), Ship.IsCruising() ? TEXT("end cruise") : TEXT("cruise"));
			Key(TEXT("T"), TEXT("next place"));
			if (Ship.HasDestination())
			{
				Key(TEXT("J"), TEXT("jump"));
			}
		}
	}

	/** One line in the middle of the view: keys and words on the view itself, over soft shade. */
	class FCueLine
	{
	public:
		explicit FCueLine(const FP& InPaint) : Paint(InPaint) {}
		void Key(const TCHAR* Button) { Parts.Add({Button, {}, true}); }
		void Say(const FString& Text, const FLinearColor& Colour) { if (!Text.IsEmpty()) { Parts.Add({Text, Colour, false}); } }
		bool IsEmpty() const { return Parts.IsEmpty(); }
		void Draw(const float Middle, const float Line) const
		{
			if (Parts.IsEmpty()) { return; }
			float Wide = 0.f;
			for (int32 I = 0; I < Parts.Num(); ++I) { Wide += Width(Parts[I])+Gap(I); }
			float X = Middle-Wide*.5f;
			SpaceHudArt::Shade(Paint, X, Line-FHintArt::Cap*.5f, Wide, FHintArt::Cap, .24f, 60.f);
			for (int32 I = 0; I < Parts.Num(); ++I)
			{
				const FPart& Part = Parts[I];
				if (Part.bKey) { SpaceHudArt::Cap(Paint, Part.Text, X, Line, FHintArt::Cap, .92f); }
				else { SpaceHudArt::Words(Paint, Part.Text, X, Line-FHintArt::Word*.60f, FHintArt::Word, Part.Colour); }
				X += Width(Part)+Gap(I);
			}
		}
		/** Controls are named in capitals on the panel. In a sentence they are words, except the short ones. */
		static FString Plain(const FString& Name)
		{
			if (Name.Len() <= 4) { return Name; }
			FString Out = Name.ToLower();
			Out[0] = FChar::ToUpper(Out[0]);
			return Out;
		}

	private:
		struct FPart { FString Text; FLinearColor Colour; bool bKey; };
		float Width(const FPart& Part) const { return Part.bKey ? FHintArt::KeyWide(Paint, Part.Text) : Paint.Measure(Part.Text, FHintArt::Word, FP::Medium); }
		float Gap(const int32 I) const { return I+1 >= Parts.Num() ? 0.f : Parts[I].bKey ? FHintArt::Between : FHintArt::After; }
		const FP& Paint;
		TArray<FPart, TInlineAllocator<6>> Parts;
	};

	void InstrumentCursor(const FP& Paint, const ASpaceShip& Ship, const float W, const float H)
	{
		const int32 Index = Ship.FocusedCockpitMfd();
		const USpaceDiegeticScreenComponent* Mfd = Ship.CockpitMfd(Index);
		const float X = W * 0.5f;
		const float Y = H * 0.5f;
		FString Action = Ship.CockpitSwitchAction();
		if (Mfd && Mfd->IsPowered() && !Mfd->HoveredButtonId().IsEmpty())
		{
			for (const FSpaceScreenButton& Button : Mfd->Buttons())
			{
				if (Button.Id == Mfd->HoveredButtonId() && Button.bEnabled)
				{
					Action = Button.Label;
					break;
				}
			}
		}
		const bool bReady = !Action.IsEmpty();
		const bool bOffline = !Ship.IsPowerPlantOnline() || !Ship.IsEnginesOnline();
		const double Stroke=Ship.FocusedCockpitPress();
		const bool bPressed = Stroke>=1.;
		const FLinearColor Pointer = bPressed ? SpaceUi::Green : bReady ? Glass : SpaceUi::Ink;
		if (bReady || bPressed)
		{
			const float Radius = bPressed ? 7.f : 11.f;
			Paint.Arc(X, Y, Radius, Dark, 4.f);
			Paint.Arc(X, Y, Radius, Pointer, 2.f);
			if (Stroke>.015 && !bPressed)
			{
				Paint.Arc(X,Y,Radius+3.f,SpaceUi::Ink,2.f,-90.f,-90.f+360.f*static_cast<float>(Stroke));
			}
		}
		Paint.Disc(X, Y, 4.f, Dark);
		Paint.Disc(X, Y, 2.2f, Pointer);
		// What a press does is said at the pointer, where the eye already is.
		FCueLine Hint(Paint);
		if (bOffline && Ship.FocusedCockpitSwitch() == INDEX_NONE)
		{
			Hint.Key(TEXT("P"));
			Hint.Say(TEXT("Restart power and engines"), Amber);
		}
		else if (bReady)
		{
			Hint.Key(TEXT("LMB"));
			Hint.Say(FCueLine::Plain(Action), SpaceUi::Ink);
		}
		Hint.Draw(X, Y+40.f);
		const bool bWaiting = Ship.IsLanded() && Ship.NavigatorInTransit();
		const bool bWarning=Ship.GroundProfile().Live && Ship.GroundProfile().Warning!=spaceflight::profile::Alert::Clear;
		FCueLine Status(Paint);
		if (bWarning) { Status.Say(TEXT("Terrain"), Amber); }
		else if (bWaiting) { Status.Say(TEXT("Departure held"), Amber); Status.Say(FCueLine::Plain(Ship.NavigatorStatus()), Amber); }
		else if (Ship.NoticeFresh() > 0.0) { Status.Say(Ship.Notice(), Amber); }
		else if (!Ship.IsLanded())
		{
			Status.Say(FString::Printf(TEXT("%.0f m/s"), Ship.SpeedMps()), SpaceUi::Ink);
			Status.Say(FString::Printf(TEXT("%.0f m"), Ship.AltitudeM()), SpaceUi::Ink);
		}
		if (bWarning || Ship.ShowsFlightHints())
		{
			Status.Key(TEXT("RMB"));
			Status.Say(TEXT("Release to steer"), SpaceUi::Ink);
		}
		Status.Draw(X, H-40.f);
	}
}

void SpaceInstruments::Hud(const FSpacePaint& Paint, const ASpaceShip& Ship, const float W, const float H, const float ViewDegrees,
	TFunctionRef<bool(const FVector&, FVector2D&)> Project)
{
	// During an unobstructed external look the aircraft itself is the
	// reference. Restore the flight instruments on release, or immediately
	// when approaching terrain, losing a system, or piloting on a route.
	const bool bOrbit = Ship.IsOrbitingShip() && Ship.IsPowerPlantOnline() && Ship.IsEnginesOnline()
		&& Ship.HullLevel()>.55 && Ship.CoreHeat()<.72 && !Ship.LeadingEdge().Visible()
		&& Ship.HostileRangeM()>20000. && !Ship.FlightCourse() && (!Ship.SurfaceRoute() || !Ship.SurfaceRoute()->Live())
		&& !Ship.IsAutoLanding() && !Ship.IsCruising() && Ship.JumpState()==ASpaceShip::EJump::None
		&& (Ship.IsLanded() || (Ship.LandingGapM()>120. && Ship.ClearanceM()>120.))
		&& (!Ship.GroundProfile().Live || Ship.GroundProfile().Warning==spaceflight::profile::Alert::Clear);
	const bool bTransfer=Ship.TransferEquipment() && Ship.PilotChairMoving();
	if (bTransfer || bOrbit || Ship.IsLookingAft() || (Ship.LookingAtCanopy() && !Ship.IsInspectingDash()))
	{
		const bool bWarning=Ship.GroundProfile().Live && Ship.GroundProfile().Warning!=spaceflight::profile::Alert::Clear;
		const bool bCrew=Ship.IsLookingAft() || Ship.NavigatorInTransit();
		FCueLine Line(Paint);
		if (bWarning) { Line.Say(TEXT("Terrain"),Amber); }
		else if (bTransfer && Ship.IsLanded()) { return; }
		else if (bCrew) { Line.Say(FCueLine::Plain(Ship.NavigatorStatus()),Ship.NavigatorInTransit() ? Amber : SpaceUi::Ink); }
		else if (Ship.NoticeFresh()>0.) { Line.Say(Ship.Notice(),Amber); }
		else if (!Ship.IsLanded() && (!bOrbit || Ship.ShowsFlightHints()))
		{
			Line.Say(FString::Printf(TEXT("%.0f m/s"),Ship.SpeedMps()),SpaceUi::Ink);
			Line.Say(FString::Printf(TEXT("%.0f m"),Ship.AltitudeM()),SpaceUi::Ink);
		}
		if (!bTransfer && (bWarning || Ship.ShowsFlightHints()))
		{
			Line.Key(Ship.IsPortGlanceHeld() ? TEXT(",") : TEXT("RMB"));
			Line.Say(TEXT("Release to steer"),SpaceUi::Ink);
		}
		Line.Draw(W*.5f,H-40.f);
		return;
	}
	if (Ship.IsInspectingDash())
	{
		InstrumentCursor(Paint, Ship, W, H);
		return;
	}
	if (!Ship.StarSystem())
	{
		return;
	}
	const float CX = W * 0.5f;
	const float CY = H * 0.5f;
	const double Altitude = Ship.AltitudeM();
	const float Header = HeaderWidth(Ship,W,ViewDegrees);
	const double Mps = Ship.SpeedMps();
	const bool bClearGlass=ClearWindscreen(Ship);
	const bool bOpen=OpenView(Ship);
	const FWyvernAperture Window(bClearGlass && !Ship.IsLanded(),Ship.GetActorTransform(),Project);
	FVector East, North, Up;
	Compass(Ship, East, North, Up);
	const bool bNearHome = Altitude < 1.5e6;

	// Project the nose itself. The third-person camera looks down, can lag behind a
	// manoeuvre, and can be orbited. Screen centre is only straight ahead at rest in 1P.
	const FVector Origin = Ship.GetActorLocation();
	const FVector Nose = Ship.GetActorForwardVector();
	const double Bank = FMath::RadiansToDegrees(FMath::Atan2(-Ship.GetActorRightVector().Dot(Up),Ship.GetActorUpVector().Dot(Up)));
	const FSpaceShipCourse* Run = Ship.FlightCourse();
	const FSpaceReturnRoute* Return = Ship.SurfaceRoute();
	const bool bReturn = !Run && Return && Return->Live();
	if (Run)
	{
		SpaceCourseDisplay::Draw(Paint, Ship, *Run, W, H, Project);
	}
	FVector2D Sight;
	const bool bSight = Project(Origin + Nose * 1.0e7, Sight) && Sight.X > 32.f && Sight.X < W - 32.f
		&& Sight.Y > 106.f && Sight.Y < H - 32.f;
	if (bSight && (!bClearGlass || !Ship.IsLanded()))
	{
		if (Ship.IsCruising())
		{
			Paint.Arc(Sight.X, Sight.Y, 17.f, FlightShade, 4.f);
			Paint.Arc(Sight.X, Sight.Y, 17.f, Glass, 2.f);
		}
		else
		{
			for (const float Sign : {-1.f, 1.f})
			{
				FlightLine(Paint, Sight + FVector2D(Sign * 15.f, 0.f), Sight + FVector2D(Sign * 34.f, 0.f), Glass, 2.f);
				FlightLine(Paint, Sight + FVector2D(Sign * 15.f, 0.f), Sight + FVector2D(Sign * 11.f, 5.f), Glass, 2.f);
			}
			FlightLine(Paint, Sight + FVector2D(0.f, 14.f), Sight + FVector2D(0.f, 22.f), Glass, 2.f);
		}
		Paint.Disc(Sight.X, Sight.Y, 3.8f, FlightShade);
		Paint.Disc(Sight.X, Sight.Y, 2.1f, Glass);
		if (!Ship.IsLanded() && !Ship.IsAutoLanding()) { MouseDemand(Paint,Ship.Steering(),Sight); }
	}

	if (bNearHome && (!bClearGlass || !Ship.IsLanded() || Ship.HasDestination()))
	{
		// Tangents to the local horizon projected through the active camera. Roll in the
		// chase rig can differ from the hull's own roll. No fictitious rungs past vertical.
		const double Pitch = FMath::Asin(FMath::Clamp(FVector::DotProduct(Nose, Up), -1.0, 1.0));
		const FVector EastOfNose = FVector::CrossProduct(Up, Nose).GetSafeNormal();
		const FVector FlatNose = FVector::CrossProduct(EastOfNose, Up);
		const float PerRadian = CX / FMath::Tan(FMath::DegreesToRadians(ViewDegrees * 0.5f));
		const bool bBankArc = !Run && bSight && Sight.Y>363.f && Sight.Y<H*.69f
			&& FMath::Abs(Sight.X-CX)<CX*.18f && Ship.GroundProfile().Live && FMath::Abs(Pitch)<1.48;
		if (bBankArc) { BankScale(Paint,Sight,Bank); }
		if (bSight && FMath::Abs(Pitch) < 1.56 && !Ship.IsLanded())
		{
			for (int32 Step = -3; Step <= 3; ++Step)
			{
				const double Rung = FMath::RoundToDouble(FMath::RadiansToDegrees(Pitch) / 10.0) * 10.0 + Step * 10.0;
				const double Angle = FMath::DegreesToRadians(Rung);
				if (FMath::Abs(Rung) > 90.0 || FMath::Abs(Angle - Pitch) * PerRadian > 300.f)
				{
					continue;
				}
				const FVector Direction = FlatNose * FMath::Cos(Angle) + Up * FMath::Sin(Angle);
				FVector2D Mid, EndPoint;
				if (!Project(Origin + Direction * 1.0e7, Mid) || !Project(Origin + (Direction + EastOfNose * 0.05) * 1.0e7, EndPoint)
					|| Mid.Y < 134.f || Mid.Y > H * 0.72f || FMath::Abs(Mid.X - CX) > CX * 0.31f)
				{
					continue;
				}
				const FVector2D Along = (EndPoint - Mid).GetSafeNormal();
				const bool bHorizon = FMath::IsNearlyZero(Rung);
				if (!bHorizon && (Run || bReturn || (bBankArc && Mid.Y < Sight.Y-126.))) { continue; }
				const float Half = bHorizon ? 224.f : 86.f;
				const float Hole = bHorizon ? 70.f : 44.f;
				const FVector2D Last=Mid+Along*(Half+24.f);
				const float Visible = bHorizon ? 1.f : Window.Visibility(Mid-Along*Half,Last,16.);
				if (Visible<=.001f) { continue; }
				for (const float Sign : {-1.f, 1.f})
				{
					const FVector2D End = Mid + Along * (Sign * Half);
					// Retain the high wing of a banked horizon while its
					// opposite wing dips behind the instrument stack.
					const float Amount = bHorizon ? Window.Visibility(End,Mid+Along*(Sign*Hole),8.) : Visible;
					if (Amount<=.001f) { continue; }
					const FLinearColor Ink = Fade(Glass, (bHorizon ? 0.9f : 0.72f)*Amount);
					if (Rung < 0.)
					{
						// Broken below the horizon, solid above.
						FlightLine(Paint,End,Mid + Along*(Sign*(Half-15.f)),Ink);
						FlightLine(Paint,Mid+Along*(Sign*(Hole+15.f)),Mid+Along*(Sign*Hole),Ink);
					}
					else { FlightLine(Paint, End, Mid + Along * (Sign * Hole), Ink); }
					const FVector2D Tick(-Along.Y, Along.X);
					FlightLine(Paint, End, End + Tick * (Rung >= 0.0 ? 6.f : -6.f), Ink);
				}
				if (!bHorizon)
				{
					const FString Degrees = FString::Printf(TEXT("%+.0f"), Rung);
					Paint.Text(Degrees, Last.X + 1.f, Last.Y - 9.f, 16.f, Fade(FlightShade,Visible), FP::Centre, FP::Bold);
					Paint.Text(Degrees, Last.X, Last.Y - 10.f, 16.f, Fade(Glass,Visible), FP::Centre, FP::Bold);
				}
			}
		}

		const double Heading = HeadingDeg(Nose, East, North);
		constexpr float TapeY = 84.f;
		const float TapeWidth = Header>0.f ? Header : 710.f;
		const float PerDegree = Header>0.f ? (Header-44.f)/90.f : 7.f;
		if (!bOpen) { FlightCue(Paint, CX - TapeWidth*.5f, TapeY - 26.f, TapeWidth, 39.f, 0.84f); }
		// White cloud behind white figures: enough shade to read them, too soft to see.
		else { SpaceHudArt::Shade(Paint, CX-TapeWidth*.5f+30.f, TapeY-22.f, TapeWidth-60.f, 28.f, .20f, 84.f); }
		for (int32 Tick = -45; Tick <= 45; ++Tick)
		{
			const int32 Degrees = FMath::RoundToInt32(Heading) + Tick;
			if (Degrees % 5 != 0)
			{
				continue;
			}
			const float X = CX + static_cast<float>(Degrees - Heading) * PerDegree;
			const int32 Wrapped = (Degrees % 360 + 360) % 360;
			const bool bMajor = Wrapped % 30 == 0;
			if (bOpen)
			{
				FlightLine(Paint,{X,TapeY+(bMajor ? 0.f : 6.f)},{X,TapeY+10.f},bMajor ? Glass : FlightLabel,1.6f);
			}
			else { Paint.Rect(X - 1.f, TapeY + (bMajor ? 0.f : 5.f), 2.f, bMajor ? 10.f : 5.f, bMajor ? Glass : FlightLabel); }
			if (bMajor && FMath::Abs(X - CX) > 54.f)
			{
				const TCHAR* Points[4] = {TEXT("N"), TEXT("E"), TEXT("S"), TEXT("W")};
				const FString Angle=Wrapped%90==0 ? FString(Points[Wrapped/90]) : FString::Printf(TEXT("%03d"),Wrapped);
				const auto& Colour=Wrapped%90==0 ? Glass : FlightLabel;
				if (bOpen) { SightText(Paint,Angle,X,TapeY-24.f,17.f,Colour,FP::Centre); }
				else { Paint.Text(Angle,X,TapeY-24.f,18.f,Colour,FP::Centre,FP::Bold); }
			}
		}
		const FString Course=FString::Printf(TEXT("%03d"),FMath::RoundToInt32(Heading)%360);
		if (bOpen) { SightText(Paint,Course,CX,TapeY-26.f,22.f,SpaceUi::Ink,FP::Centre,FP::Bold,75); }
		else
		{
			Paint.Rect(CX - 34.f, TapeY - 26.f, 68.f, 27.f, FlightShade);
			Paint.Text(Course,CX,TapeY-26.f,22.f,SpaceUi::Ink,FP::Centre,FP::Mono);
		}
		Paint.Triangle({CX, TapeY + 11.f}, {CX + 6.f, TapeY + 1.f}, {CX - 6.f, TapeY + 1.f}, Glass);
		if (!Run && !bReturn && Ship.HasDestination())
		{
			const FVector To = (Ship.DestinationCm() - Origin).GetSafeNormal();
			const FVector Flat = To - Up * FVector::DotProduct(To, Up);
			if (Flat.SizeSquared() > 1.0e-6)
			{
				const double Off = FMath::Fmod(HeadingDeg(Flat.GetSafeNormal(), East, North) - Heading + 540.0, 360.0) - 180.0;
				const float X = CX + static_cast<float>(FMath::Clamp(Off, -45.0, 45.0)) * PerDegree;
				Diamond(Paint, FVector2D(X, TapeY + 7.f), 6.f, Amber, 2.f);
			}
		}
	}

	FlightReadouts(Paint, Ship, CX, CY, Altitude, bNearHome, Up);

	// The green flight path marker stays on the actual velocity vector in drift.
	if (Mps > 3.0 && !Ship.IsLanded())
	{
		FVector2D Way;
		if (Project(Origin + Ship.Velocity().GetSafeNormal() * 1.0e7, Way) && Way.Y > 104.f && Way.Y < H * 0.79f
			&& Way.X > 24.f && Way.X < W - 24.f && (!bSight || (Way - Sight).SizeSquared() > 16.0))
		{
			const float Amount=Window.Visibility(Way-FVector2D(20.,0.),Way+FVector2D(20.,0.),10.);
			if (Amount>.001f)
			{
				const auto Ink=Fade(FlightPath,Amount);
				Paint.Arc(Way.X, Way.Y, 8.f, Fade(FlightShade,Amount), 4.f);
				Paint.Arc(Way.X, Way.Y, 8.f, Ink, 2.f);
				FlightLine(Paint, Way - FVector2D(20.f, 0.f), Way - FVector2D(8.f, 0.f), Ink, 2.f);
				FlightLine(Paint, Way + FVector2D(8.f, 0.f), Way + FVector2D(20.f, 0.f), Ink, 2.f);
				FlightLine(Paint, Way - FVector2D(0.f, 16.f), Way - FVector2D(0.f, 8.f), Ink, 2.f);
			}
		}
	}

	// The destination: a diamond on it with its name and distance, or an arrow toward it.
	if (bReturn) { ReturnCue(Paint,Ship,Return->Chart,W,H,Project); }
	if (!Run && !bReturn && Ship.HasDestination())
	{
		FVector2D At;
		const bool bAhead = Project(Ship.DestinationCm(), At);
		const FString Range = Metres(Ship.DestinationDistanceM());
		const bool bOnView = bAhead && At.X > 40.f && At.X < W - 40.f && At.Y > 110.f && At.Y < H * 0.72f;
		if (bOnView)
		{
			Diamond(Paint, At, 16.f, Amber, 2.f);
			Paint.Text(Ship.DestinationName(), At.X, At.Y + 22.f, 19.f, Amber, FP::Centre, FP::Bold);
			Paint.Text(Range, At.X, At.Y + 44.f, 19.f, Amber, FP::Centre, FP::Mono);
		}
		else
		{
			// Off the view: on a ring round the cross, toward where it lies.
			FVector2D Way = bAhead ? At - FVector2D(CX, CY) : FVector2D(FVector::DotProduct(Ship.DestinationCm() - Ship.GetActorLocation(), Ship.GetActorRightVector()),
				-FVector::DotProduct(Ship.DestinationCm() - Ship.GetActorLocation(), Ship.GetActorUpVector()));
			Way = Way.GetSafeNormal();
			if (Way.IsNearlyZero())
			{
				Way = FVector2D(0.0, 1.0);
			}
			const FVector2D P = FVector2D(CX, CY) + Way * 230.f;
			Caret(Paint, P, 15.f, FMath::RadiansToDegrees(FMath::Atan2(Way.X, -Way.Y)), Amber);
			const FVector2D Label = FVector2D(CX, CY) + Way * 268.f;
			Paint.Text(Ship.DestinationName() + TEXT("  ") + Range, Label.X, Label.Y - 10.f, 18.f, Amber, Way.X > 0.3 ? FP::Left : Way.X < -0.3 ? FP::Right : FP::Centre, FP::Bold);
		}
	}

	// Orders from above, in a fleet battle where the player serves under another: the words, and the ship they are on.
	if (!Ship.FleetOrders.IsEmpty())
	{
		SpaceUi::Label(Paint, FString::Printf(TEXT("Orders  ·  %s"), *Ship.FleetOrders), CX, 100.f, 14.f, Amber, FP::Centre);
		FVector2D At;
		if (const AActor* Ordered = Ship.FleetTarget.Get(); Ordered && Project(Ordered->GetActorLocation(), At))
		{
			Paint.Arc(At.X, At.Y, 30.f, Amber, 2.f, 0.f, 360.f, 8.f);
			SpaceUi::Label(Paint, TEXT("Ordered target"), At.X, At.Y + 36.f, 11.f, Amber, FP::Centre);
		}
	}
	// Hostile ships: a red bracket on each; on the one the sight is locked to, its shield and
	// hull, and a ring where to aim so that shots meet it.
	const FLinearColor Red(1.f, 0.22f, 0.16f, 0.95f);
	if (const ASpaceBattle* Fight = Ship.Fight())
	{
		// Ships that have no quarrel with the pilot: a small mark in their faction's colour, and who they are. Those of
		// one flight close together on the screen share one label ("x3"), and labels that would cover each other are
		// stacked, so that a crowd far off reads as who is there rather than a smudge.
		struct FTag
		{
			FVector2D At;
			FString Name;
			FLinearColor Colour;
			double Far = 0.0;
			int32 Count = 1;
		};
		TArray<FTag> Tags;
		for (const ASpaceRaider* Other : Fight->Craft())
		{
			FVector2D At;
			if (Other->IsHostile() || !Project(Other->GetActorLocation(), At) || At.X < 30.f || At.X > W - 30.f || At.Y < 100.f || At.Y > H * 0.74f)
			{
				continue;
			}
			const FLinearColor Theirs = FSpaceFactions::Info(Other->Faction()).Colour;
			const double Far = FVector::Dist(Other->GetActorLocation(), Ship.GetActorLocation()) * 0.01;
			Paint.Line(At.X, At.Y - 13.f, At.X + 13.f, At.Y, Theirs, 1.6f);
			Paint.Line(At.X + 13.f, At.Y, At.X, At.Y + 13.f, Theirs, 1.6f);
			Paint.Line(At.X, At.Y + 13.f, At.X - 13.f, At.Y, Theirs, 1.6f);
			Paint.Line(At.X - 13.f, At.Y, At.X, At.Y - 13.f, Theirs, 1.6f);
			// (One that stands by the pilot says so: it will go for whoever is on her tail.)
			const bool bPlain = !PriorFlightHud();
			FString Name = Other->StandsByPlayer() && !bPlain ? Other->Title().ToUpper() + TEXT("  ·  WITH YOU") : bPlain ? Other->Title() : Other->Title().ToUpper();
			if (bPlain && Other->StandsByPlayer()) { Paint.Disc(At.X, At.Y, 2.6f, Theirs); }   // (a filled heart to the mark: with you)
			// "Red 1" to "Red 5", close together, are "Red x5".
			if (int32 Gap = INDEX_NONE; bPlain && Name.FindLastChar(TEXT(' '), Gap) && Gap > 0 && Name.Mid(Gap + 1).IsNumeric() && Far > 1500.0) { Name.LeftInline(Gap); }
			FTag* Same = Tags.FindByPredicate([&](const FTag& Tag) { return Tag.Name == Name && FVector2D::Distance(Tag.At, At) < (bPlain ? 110.f : 70.f); });
			if (Same)
			{
				++Same->Count;
				Same->Far = FMath::Min(Same->Far, Far);
			}
			else
			{
				Tags.Add({At, Name, Theirs, Far, 1});
			}
		}
		TArray<FVector2D> Placed;
		for (const FTag& Tag : Tags)
		{
			float Y = Tag.At.Y - 38.f;
			for (int32 Try = 0; Try < 8 && Placed.ContainsByPredicate([&](const FVector2D& P) { return FMath::Abs(P.X - Tag.At.X) < 170.f && FMath::Abs(P.Y - Y) < 17.f; }); ++Try)
			{
				Y -= 18.f;
			}
			const bool bRangeShown = Placed.ContainsByPredicate([&](const FVector2D& P) { return FMath::Abs(P.X - Tag.At.X) < 80.f && FMath::Abs(P.Y - (Tag.At.Y + 19.f)) < 17.f; });
			Placed.Add(FVector2D(Tag.At.X, Y));
			const FString Line = Tag.Count > 1 ? FString::Printf(TEXT("%s  x%d"), *Tag.Name, Tag.Count) : Tag.Name;
			if (PriorFlightHud()) { Paint.Text(Line, Tag.At.X, Y, 15.f, Tag.Colour, FP::Centre, FP::Bold); }
			else { SpaceHudArt::Words(Paint, Line, Tag.At.X, Y, 15.f, Tag.Colour, FP::Centre, FP::Medium); }
			if (!bRangeShown)
			{
				Paint.Text(Metres(Tag.Far), Tag.At.X, Tag.At.Y + 19.f, 16.f, Tag.Colour, FP::Centre, PriorFlightHud() ? FP::Mono : FP::Medium);
				Placed.Add(FVector2D(Tag.At.X, Tag.At.Y + 19.f));
			}
		}
		const ASpaceRaider* Locked = Ship.LockedRaider();
		// (Ranges of hostiles bunched together on the screen: the locked one's, else the first, shown with a count.)
		TArray<TPair<FVector2D, int32>> RangesShown;
		for (const ASpaceRaider* Raider : Fight->Raiders())
		{
			FVector2D At;
			const bool bAhead = Project(Raider->GetActorLocation(), At);
			const bool bOn = bAhead && At.X > 30.f && At.X < W - 30.f && At.Y > 100.f && At.Y < H * 0.74f;
			const double Far = FVector::Dist(Raider->GetActorLocation(), Ship.GetActorLocation()) * 0.01;
			if (bOn)
			{
				// Far off, a bunch of them is one mark with its range, not a tangle of brackets.
				if (!PriorFlightHud() && Raider != Locked && Far > 8000.0)
				{
					if (TPair<FVector2D, int32>* Bunch = RangesShown.FindByPredicate([&](const TPair<FVector2D, int32>& Shown) { return FVector2D::Distance(Shown.Key, At) < 44.f; })) { ++Bunch->Value; continue; }
				}
				const float Box = Raider == Locked ? 26.f : 18.f;
				for (const float SX : {-1.f, 1.f})
				{
					for (const float SY : {-1.f, 1.f})
					{
						Paint.Line(At.X + SX * Box, At.Y + SY * Box, At.X + SX * Box * 0.45f, At.Y + SY * Box, Red, 2.f);
						Paint.Line(At.X + SX * Box, At.Y + SY * Box, At.X + SX * Box, At.Y + SY * Box * 0.45f, Red, 2.f);
					}
				}
				TPair<FVector2D, int32>* Near = RangesShown.FindByPredicate([&](const TPair<FVector2D, int32>& Shown) { return FVector2D::Distance(Shown.Key, At) < 60.f; });
				if (!Near || Raider == Locked)
				{
					if (bOpen) { SpaceHudArt::Words(Paint, Metres(Far), At.X, At.Y + Box + 6.f, 17.f, Red, FP::Centre, FP::Medium); }
					else { Paint.Text(Metres(Far), At.X, At.Y + Box + 6.f, 18.f, Red, FP::Centre, FP::Mono); }
					RangesShown.Add(TPair<FVector2D, int32>(At, 1));
				}
				else if (++Near->Value == 2)
				{
					Paint.Text(TEXT("+"), Near->Key.X + 52.f, Near->Key.Y + 24.f, 18.f, Red, FP::Left, FP::Mono);
				}
				if (Raider == Locked)
				{
					Paint.Bar(At.X - 40.f, At.Y - Box - 22.f, 80.f, 5.f, Raider->ShieldShare(), Glass);
					Paint.Bar(At.X - 40.f, At.Y - Box - 13.f, 80.f, 5.f, Raider->HullShare(), Red);
				}
			}
			else if (Raider == Locked || Far < 3000.0)
			{
				FVector2D Way = bAhead ? At - FVector2D(CX, CY) : FVector2D(FVector::DotProduct(Raider->GetActorLocation() - Ship.GetActorLocation(), Ship.GetActorRightVector()),
					-FVector::DotProduct(Raider->GetActorLocation() - Ship.GetActorLocation(), Ship.GetActorUpVector()));
				Way = Way.IsNearlyZero() ? FVector2D(0.0, 1.0) : Way.GetSafeNormal();
				Caret(Paint, FVector2D(CX, CY) + Way * 190.f, Raider == Locked ? 15.f : 10.f, FMath::RadiansToDegrees(FMath::Atan2(Way.X, -Way.Y)), Red);
			}
		}
		if (Locked)
		{
			FVector2D Lead;
			if (Project(Ship.LeadOn(*Locked), Lead) && Lead.Y < H * 0.74f && FVector::Dist(Locked->GetActorLocation(), Ship.GetActorLocation()) < 400000.0)
			{
				// (Where to put the nose. When the guns bear on it of themselves the ring closes up and brightens: fire.)
				const bool bBears = Ship.GunsBear();
				const FLinearColor Ring = bBears ? FLinearColor(1.f, 0.92f, 0.55f, 1.f) : Red;
				Paint.Arc(Lead.X, Lead.Y, bBears ? 8.f : 11.f, Ring, bBears ? 3.f : 2.f);
				Paint.Rect(Lead.X - 1.5f, Lead.Y - 1.5f, 3.f, 3.f, Ring);
				if (bBears)
				{
					Paint.Arc(Lead.X, Lead.Y, 15.f, Fade(Ring, 0.45f), 1.5f);
				}
			}
		}
		if (Ship.HostileRangeM() < 20000.0)
		{
			const float Wide = Paint.Measure(TEXT("HOSTILE"), 20.f, FP::Bold, 160) + 60.f;
			if (bOpen)
			{
				SpaceHudArt::Shade(Paint, CX-Wide*.5f+20.f, 150.f, Wide-40.f, 20.f, .20f, 60.f);
				SightText(Paint, TEXT("HOSTILE"), CX, 151.f, 17.f, Red, FP::Centre, FP::Bold, 160);
			}
			else
			{
				SpaceUi::Gradient(Paint, CX - Wide * 0.5f, 144.f, Wide * 0.5f, 34.f, Fade(Red, 0.f), Fade(Red, 0.28f), true);
				SpaceUi::Gradient(Paint, CX, 144.f, Wide * 0.5f, 34.f, Fade(Red, 0.28f), Fade(Red, 0.f), true);
				Paint.Text(TEXT("HOSTILE"), CX, 150.f, 20.f, Red, FP::Centre, FP::Bold, 160);
			}
		}
		if (Locked)
		{
			// Who it is, how good they look to be, and how it stands: a card at the right of the view.
			static const TCHAR* Grades[] = {TEXT("GREEN"), TEXT("STEADY"), TEXT("SEASONED"), TEXT("AN ACE")};
			const float CardX = W - 356.f;
			const float CardY = 150.f;
			if (bOpen)
			{
				// No frame: the name, how far, and two fine bars that run out towards the middle of the view.
				const float Edge = W - 64.f, Wide = 214.f;
				SpaceHudArt::Shade(Paint, Edge-Wide, CardY, Wide, 82.f, .20f, 110.f);
				SpaceHudArt::Words(Paint, Locked->Title(), Edge, CardY, 21.f, SpaceUi::Ink, FP::Right);
				SpaceHudArt::Words(Paint, FString::Printf(TEXT("%s   %s"), Grades[FMath::Clamp(Locked->Grade(), 0, 3)],
					*Metres(FVector::Dist(Locked->GetActorLocation(), Ship.GetActorLocation()) * 0.01)), Edge, CardY+27.f, 16.f, Red, FP::Right);
				const auto Bar = [&](const float Y, const double Share, const FLinearColor& Tint)
				{
					const float Full = Wide*static_cast<float>(FMath::Clamp(Share, 0., 1.));
					SpaceHudArt::Round(Paint, Edge-Wide-1.f, Y-1.f, Wide+2.f, 6.f, 3.f, FLinearColor(0.f, .006f, .012f, .42f));
					SpaceHudArt::Round(Paint, Edge-Wide, Y, Wide, 4.f, 2.f, FLinearColor(1.f, 1.f, 1.f, .15f));
					if (Full > 4.f) { SpaceHudArt::Round(Paint, Edge-Full, Y, Full, 4.f, 2.f, Tint); }
				};
				Bar(CardY+56.f, Locked->ShieldShare(), Glass);
				Bar(CardY+65.f, Locked->HullShare(), Red);
				SpaceHudArt::Words(Paint, Locked->FlightCue(), Edge, CardY+76.f, 14.f, FlightLabel, FP::Right);
			}
			else
			{
			SpaceUi::Panel(Paint, CardX, CardY, 320.f, 128.f, 14.f, Fade(Red, 0.7f), 0.85f);
			SpaceUi::Label(Paint, TEXT("LOCKED"), CardX + 18.f, CardY + 12.f, 12.f, Red);
			SpaceUi::Label(Paint, Grades[FMath::Clamp(Locked->Grade(), 0, 3)], CardX + 302.f, CardY + 12.f, 12.f, GlassDim, FP::Right);
			Paint.Text(Locked->Title().ToUpper(), CardX + 18.f, CardY + 30.f, 21.f, SpaceUi::Ink, FP::Left, FP::Bold, 40);
			SpaceUi::Label(Paint, TEXT("SHIELD"), CardX + 18.f, CardY + 66.f, 11.f, GlassDim);
			SpaceUi::Meter(Paint, CardX + 96.f, CardY + 68.f, 206.f, 8.f, Locked->ShieldShare(), Glass, 20);
			SpaceUi::Label(Paint, TEXT("HULL"), CardX + 18.f, CardY + 84.f, 11.f, GlassDim);
			SpaceUi::Meter(Paint, CardX + 96.f, CardY + 86.f, 206.f, 8.f, Locked->HullShare(), Red, 20);
			Paint.Text(Metres(FVector::Dist(Locked->GetActorLocation(), Ship.GetActorLocation()) * 0.01), CardX + 302.f, CardY + 100.f, 17.f, SpaceUi::Ink, FP::Right, FP::Mono);
			SpaceUi::Label(Paint, Locked->FlightCue(), CardX + 18.f, CardY + 104.f, 11.f, GlassDim);
			}
		}
		// The pilot's own fighters: a small chevron on each, and who flies it.
		for (const ASpaceRaider* Mine : Fight->Escorts())
		{
			FVector2D At;
			if (Mine->IsAlive() && Project(Mine->GetActorLocation(), At) && At.X > 30.f && At.X < W - 30.f && At.Y > 100.f && At.Y < H * 0.74f)
			{
				Paint.Line(At.X - 11.f, At.Y + 8.f, At.X, At.Y - 9.f, SpaceUi::Green, 2.f);
				Paint.Line(At.X, At.Y - 9.f, At.X + 11.f, At.Y + 8.f, SpaceUi::Green, 2.f);
				Paint.Text(Mine->Pilot(), At.X, At.Y + 13.f, 14.f, SpaceUi::Green, FP::Centre);
			}
		}
	}
	if (Ship.IsMiningMode())
	{
		Paint.Text(Ship.MiningWhat().IsEmpty() ? FString(TEXT("MINING LASER")) : FString::Printf(TEXT("CUTTING %s   %.0f%% LEFT"), *Ship.MiningWhat().ToUpper(), Ship.MiningLeft() * 100.0), CX,
			CY + 110.f, 20.f, Amber, FP::Centre, FP::Bold);
	}

	// A pad within reach: a square on it.
	const bool bHidePad = bReturn && (!Return->Chart.Guidance.Port ||
		(!Return->Chart.Guidance.Near && !Return->Chart.Guidance.Cleared));
	if (const ASpaceShip::FPad* Pad = Run || bHidePad ? nullptr : Ship.LandingPad())
	{
		ApproachScope(Paint, Ship, *Pad, W, H);
		FVector2D At;
		if (Project(Pad->CentreCm, At) && At.Y < H * 0.72f && !Ship.IsLanded())
		{
			Paint.Frame(At.X - 13.f, At.Y - 13.f, 26.f, 26.f, Glass, 2.f);
			Paint.Text(Pad->Callsign() + TEXT("  ") + Metres(FVector::Dist(Pad->CentreCm, Ship.GetActorLocation()) * 0.01), At.X - 20.f, At.Y - 10.f, 18.f, Glass, FP::Right);
		}
	}

	// What the drives are doing, under the cross.
	const bool bHoldForSeat = Ship.IsLanded() && Ship.NavigatorInTransit();
	const bool bClearPane = ClearWindscreen(Ship);
	const float MessageY=CY+(bClearPane ? 88.f : 137.f);
	const float LineY = MessageY-(bHoldForSeat ? 48.f : 0.f);
	if (bHoldForSeat)
	{
		// Keep the live departure interlock on its own line until the
		// traveller clears. Timed notices can otherwise outlive the hold.
		if (bOpen)
		{
			FCueLine Held(Paint);
			Held.Say(TEXT("Departure held"), Amber);
			Held.Say(FCueLine::Plain(Ship.NavigatorStatus()), SpaceUi::Ink);
			Held.Draw(CX, MessageY+12.f);
		}
		else
		{
		const FString Wait = FString(TEXT("DEPARTURE HELD    /    ")) + Ship.NavigatorStatus();
		const float Width = Paint.Measure(Wait, 19.f, FP::Bold) + 46.f;
		FlightCue(Paint, CX - Width * .5f, MessageY-6.f, Width, 40.f);
		Paint.Text(Wait, CX, MessageY, 19.f, Amber, FP::Centre, FP::Bold);
		}
	}
	if (Ship.JumpState() == ASpaceShip::EJump::Spooling)
	{
		if (bOpen)
		{
			FCueLine Spool(Paint);
			Spool.Say(TEXT("Hyperdrive spooling"), Amber);
			Spool.Draw(CX, LineY+14.f);
		}
		else { Paint.Text(TEXT("HYPERDRIVE SPOOLING"), CX, LineY, 24.f, Amber, FP::Centre, FP::Bold); }
		Paint.Bar(CX - 170.f, LineY + 36.f, 340.f, 6.f, Ship.JumpProgress(), Amber);
	}
	else if (Ship.IsAutoLanding())
	{
		if (bOpen)
		{
			FCueLine Lands(Paint);
			Lands.Say(TEXT("Autoland"), Amber);
			Lands.Say(FCueLine::Plain(Ship.ApproachStage()), SpaceUi::Ink);
			Lands.Draw(CX, LineY+12.f);
		}
		else { Paint.Text(FString(TEXT("AUTOLAND   /   ")) + Ship.ApproachStage(), CX, LineY, 20.f, Amber, FP::Centre, FP::Bold); }
	}
	else if (Ship.NoticeFresh() > 0.0)
	{
		const float Fresh = static_cast<float>(FMath::Clamp(Ship.NoticeFresh(), 0.0, 1.0));
		if (bOpen)
		{
			const float Said = Paint.Measure(Ship.Notice(), 18.f, FP::Medium, 40);
			SpaceHudArt::Shade(Paint, CX-Said*.5f, LineY, Said, 22.f, .24f*Fresh, 66.f);
			SpaceHudArt::Words(Paint, Ship.Notice(), CX, LineY, 18.f, Fade(Amber, Fresh), FP::Centre, FP::Medium, 40);
		}
		else
		{
		const float Wide = Paint.Measure(Ship.Notice(), 22.f, FP::Bold, 40) + 80.f;
		SpaceUi::Gradient(Paint, CX - Wide * 0.5f, LineY - 6.f, Wide * 0.5f, 40.f, Fade(Pane, 0.f), Fade(Pane, 0.9f * Fresh), true);
		SpaceUi::Gradient(Paint, CX, LineY - 6.f, Wide * 0.5f, 40.f, Fade(Pane, 0.9f * Fresh), Fade(Pane, 0.f), true);
		Paint.Text(Ship.Notice(), CX, LineY, 22.f, Fade(Amber, Fresh), FP::Centre, FP::Bold, 40);
		}
	}
	// On the glass it shares the one line with the drives and the notices: lower down it lay across the dash screens.
	if (Ship.IsRefuelling() && bOpen)
	{
		if (Ship.JumpState() != ASpaceShip::EJump::Spooling && !Ship.IsAutoLanding() && Ship.NoticeFresh() <= 0.0)
		{
			FCueLine Fuel(Paint);
			Fuel.Say(TEXT("Taking on fuel"), SpaceUi::Ink);
			Fuel.Say(FString::Printf(TEXT("%.0f%%"), Ship.JumpFuel() * 100.0), Glass);
			Fuel.Draw(CX, LineY+12.f);
		}
	}
	else if (Ship.IsRefuelling())
	{
		Paint.Text(FString::Printf(TEXT("TAKING ON FUEL  %.0f%%"), Ship.JumpFuel() * 100.0), CX, CY + 189.f, 20.f, Glass, FP::Centre);
	}
	TerrainWarning(Paint,Ship,Bank,W,H,Project);
	HelmKeys(Paint, Ship, W, Header);
	if (!bHoldForSeat && Ship.IsLanded() && Ship.DepartureSeconds() > 0.)
	{
		const float StageY=bClearPane ? CY+40.f : H*.66f;
		FlightCue(Paint, CX - 166.f, StageY-6.f, 332.f, 40.f);
		Paint.Text(Ship.ApproachStage(), CX, StageY, 20.f, SpaceUi::Green, FP::Centre, FP::Bold);
	}

	// The white-out of the jump, over everything.
	const double Flash = Ship.Flash();
	if (Flash > 0.0)
	{
		Paint.Rect(0.f, 0.f, W, H, FLinearColor(0.85f, 0.93f, 1.f, static_cast<float>(FMath::Clamp(Flash, 0.0, 1.0))));
	}
}

// --- the map ----------------------------------------------------------------------------------

void SpaceInstruments::Map(const FSpacePaint& Paint, const ASpaceShip& Ship, const float W, const float H)
{
	if (!Ship.StarSystem())
	{
		return;
	}
	const FSpaceSystem& System = *Ship.StarSystem();
	const EView View = Ship.MapView();
	// As the menus are: the world behind goes dark, no frame; views along the top, the map, and the list of places beside it.
	const SpaceUi::FMenuLook Look;
	const FLinearColor Bright(.96f, .975f, .99f, 1.f), Plain(.86f, .90f, .94f, .92f), Quiet(.74f, .80f, .86f, .62f), Hair(.80f, .88f, .96f, .11f), Lit(.62f, .88f, 1.f, 1.f);
	Paint.Rect(0.f, 0.f, W, H, FLinearColor(.006f, .009f, .013f, .86f));
	const float SW = FMath::Min(W - 144.f, 1700.f);
	const float X = (W - SW) * .5f;
	const float ListW = 392.f;
	// The map itself is two units wide to one high.
	const float MapW = SW - ListW - 56.f;
	const float MapH = MapW * 0.5f;
	const float Y = 224.f;

	// The four views (named for the system she is in).
	const FString Tabs[4] = {SpaceUi::Proper(System.Place(FSpaceSystem::Sun).Name) + TEXT(" system"), SpaceUi::Proper(System.Place(FSpaceSystem::Home).Name) + TEXT(" space"),
		SpaceUi::Proper(System.Place(FSpaceSystem::Home).Name) + TEXT(" surface"), TEXT("Galaxy")};
	float TabX = X;
	for (int32 Tab = 0; Tab < 4; ++Tab)
	{
		const bool bOn = static_cast<int32>(View) == Tab;
		TabX += SpaceUi::Key(Paint, FString::FromInt(Tab + 1), FString(), TabX, 52.f, bOn ? .9f : .5f) + 12.f;
		const float TabW = Paint.Measure(Tabs[Tab], 21.f, FP::Medium);
		Paint.Text(Tabs[Tab], TabX, 53.f, 21.f, bOn ? Bright : Quiet, FP::Left, FP::Medium);
		if (bOn) { SpaceHudArt::Round(Paint, TabX, 92.f, TabW, 3.f, 1.5f, Lit); }
		TabX += TabW + 40.f;
	}
	Paint.Rect(X, 95.f, SW, 1.f, Hair);
	Paint.Text(TEXT("Navigation"), X - 2.f, 128.f, 44.f, Bright, FP::Left, FP::Light);

	SpaceHudArt::Round(Paint, X, Y, MapW, MapH, 14.f, FLinearColor(.003f, .010f, .016f, .70f));
	const ASpaceShip::FChart& Chart = Ship.GalaxyChart();
	const auto OnMap = [&](const FVector2D& At) { return FVector2D(X + (At.X + 2.f) / 4.f * MapW, Y + (1.f - At.Y) / 2.f * MapH); };
	if (View == EView::Galaxy)
	{
		// The galaxy: its stars, joined by the hyperlanes; where she is, and the way to where she is going.
		for (const FIntPoint& Lane : Chart.Lanes)
		{
			bool bOnPath = false;
			for (int32 Step = 0; Step + 1 < Chart.Path.Num(); ++Step)
			{
				bOnPath |= (Chart.Path[Step] == Lane.X && Chart.Path[Step + 1] == Lane.Y) || (Chart.Path[Step] == Lane.Y && Chart.Path[Step + 1] == Lane.X);
			}
			const FVector2D A = OnMap(GalaxyPoint(Chart, Lane.X));
			const FVector2D B = OnMap(GalaxyPoint(Chart, Lane.Y));
			Paint.Line(A.X, A.Y, B.X, B.Y, bOnPath ? Amber : FLinearColor(.85f, .92f, 1.f, .22f), bOnPath ? 3.f : 1.5f);
		}
		for (int32 Star = 0; Star < Chart.Stars.Num(); ++Star)
		{
			const ASpaceShip::FChartStar& Each = Chart.Stars[Star];
			const FVector2D At = OnMap(GalaxyPoint(Chart, Star));
			const bool bHere = Star == Chart.Here;
			const bool bRoute = Star == Chart.Route;
			const bool bHover = Star == Ship.MapHoverStar();
			Paint.Disc(At.X, At.Y, bHere ? 11.f : 8.f, Each.Colour);
			if (bHere)
			{
				Paint.Arc(At.X, At.Y, 20.f, Glass, 2.f);
			}
			if (bRoute)
			{
				Paint.Arc(At.X, At.Y, 24.f, Amber, 2.5f);
			}
			if (bHover)
			{
				Paint.Arc(At.X, At.Y, 28.f, SpaceUi::Ink, 1.5f);
			}
			Paint.Text(SpaceUi::Proper(Each.Name), At.X + 18.f, At.Y - 30.f, 20.f, bRoute ? Amber : Bright, FP::Left, FP::Medium);
			Paint.Text(Each.Note, At.X + 18.f, At.Y - 6.f, 15.f, Quiet);
		}
		if (Chart.Stars.IsEmpty())
		{
			Paint.Text(TEXT("No other stars charted from here"), X + MapW*.5f, Y + MapH*.5f - 14.f, 21.f, Quiet, FP::Centre, FP::Medium);
		}
		const FVector2D C = Ship.MapCursor();
		const FVector2D Cursor = OnMap(C);
		if (!Chart.Stars.IsEmpty())
		{
			Paint.Line(Cursor.X - 16.f, Cursor.Y, Cursor.X - 5.f, Cursor.Y, Bright, 2.f);
			Paint.Line(Cursor.X + 5.f, Cursor.Y, Cursor.X + 16.f, Cursor.Y, Bright, 2.f);
			Paint.Line(Cursor.X, Cursor.Y - 16.f, Cursor.X, Cursor.Y - 5.f, Bright, 2.f);
			Paint.Line(Cursor.X, Cursor.Y + 5.f, Cursor.X, Cursor.Y + 16.f, Bright, 2.f);
		}
		Paint.Text(TEXT("Click a star: the way there is plotted, lane by lane, and the first gate becomes the destination"), X + 22.f, Y + MapH - 38.f, 17.f, Quiet);
	}
	else if (View == EView::Surface)
	{
		SurfaceMap(Paint, Ship, X, Y, MapW, MapH, 16.f, true);
	}
	else
	{
		Schematic(Paint, Ship, View, FVector2D(X + MapW * 0.5f, Y + MapH * 0.5f), MapH * 0.5f, 17.f, true);
		const FVector2D C = Ship.MapCursor();
		const FVector2D Cursor(X + (C.X + 2.f) / 4.f * MapW, Y + (1.f - C.Y) / 2.f * MapH);
		Paint.Line(Cursor.X - 16.f, Cursor.Y, Cursor.X - 5.f, Cursor.Y, Bright, 2.f);
		Paint.Line(Cursor.X + 5.f, Cursor.Y, Cursor.X + 16.f, Cursor.Y, Bright, 2.f);
		Paint.Line(Cursor.X, Cursor.Y - 16.f, Cursor.X, Cursor.Y - 5.f, Bright, 2.f);
		Paint.Line(Cursor.X, Cursor.Y + 5.f, Cursor.X, Cursor.Y + 16.f, Bright, 2.f);
		Paint.Text(View == EView::System ? TEXT("Orbits are drawn closer together than they are") : TEXT("Distance from Arden on a logarithmic scale"), X + 22.f,
			Y + MapH - 38.f, 17.f, Quiet);
	}
	// The places, with how far each is: as many as there are, in the height of the map. (The stars, on the galaxy map.)
	const float ListX = X + MapW + 56.f;
	Paint.Text(View == EView::Galaxy ? TEXT("Stars") : TEXT("Places"), ListX, Y - 32.f, 17.f, Quiet, FP::Left, FP::Medium);
	Paint.Text(View == EView::Galaxy ? TEXT("Lanes") : TEXT("Distance"), ListX + ListW, Y - 32.f, 17.f, Quiet, FP::Right, FP::Medium);
	Paint.Rect(ListX, Y - 3.f, ListW, 1.f, Fade(Hair, 1.6f));
	// The light behind the one chosen, and a fainter one behind the one the cursor is on.
	const auto Mark = [&](const float Top, const float High, const bool bChosen)
	{
		SpaceHudArt::Round(Paint, ListX - 16.f, Top + 1.f, ListW + 32.f, High - 2.f, 9.f, FLinearColor(.84f, .92f, 1.f, bChosen ? .115f : .06f));
		if (bChosen) { SpaceHudArt::Round(Paint, ListX - 16.f, Top + High*.27f, 3.f, High*.46f, 1.5f, Amber); }
	};
	const planet::Vec3d Here = ShipM(Ship);
	if (View == EView::Galaxy)
	{
		const float StarH = FMath::Clamp(MapH / FMath::Max(Chart.Stars.Num(), 1), 34.f, 62.f);
		float StarY = Y;
		for (int32 Star = 0; Star < Chart.Stars.Num(); ++Star)
		{
			const bool bRoute = Star == Chart.Route;
			if (bRoute || Star == Ship.MapHoverStar())
			{
				Mark(StarY, StarH, bRoute);
			}
			// (How many lanes from here, by the lanes as they are joined.)
			int32 Hops = -1;
			{
				TArray<int32> Depth;
				Depth.Init(-1, Chart.Stars.Num());
				TArray<int32> Queue = {Chart.Here};
				if (Chart.Stars.IsValidIndex(Chart.Here))
				{
					Depth[Chart.Here] = 0;
				}
				for (int32 Head = 0; Head < Queue.Num() && Chart.Stars.IsValidIndex(Chart.Here); ++Head)
				{
					for (const FIntPoint& Lane : Chart.Lanes)
					{
						const int32 Next = Lane.X == Queue[Head] ? Lane.Y : Lane.Y == Queue[Head] ? Lane.X : -1;
						if (Next >= 0 && Depth[Next] < 0)
						{
							Depth[Next] = Depth[Queue[Head]] + 1;
							Queue.Add(Next);
						}
					}
				}
				Hops = Depth[Star];
			}
			Paint.Disc(ListX + 5.f, StarY + StarH * 0.5f, 5.f, Chart.Stars[Star].Colour);
			Paint.Text(SpaceUi::Proper(Chart.Stars[Star].Name), ListX + 24.f, StarY + StarH * 0.5f - 13.f, 21.f, bRoute ? Bright : Plain, FP::Left, FP::Medium);
			Paint.Text(Star == Chart.Here ? FString(TEXT("here")) : Hops < 0 ? FString(TEXT("-")) : FString::FromInt(Hops), ListX + ListW, StarY + StarH * 0.5f - 12.f, 19.f,
				bRoute ? Amber : Plain, FP::Right, FP::Medium);
			Paint.Rect(ListX, StarY + StarH - 1.f, ListW, 1.f, Fade(Hair, .55f));
			StarY += StarH;
		}
	}
	else
	{
	// What this view shows; when there is more than fits, it follows the place pointed at.
	TArray<int32> Listed;
	for (int32 Index = 0; Index < System.Num(); ++Index) { if (SpaceInstruments::MapShows(System, View, Index)) { Listed.Add(Index); } }
	const float ListH = H - 78.f - 34.f - Y;
	const float RowH = FMath::Clamp(ListH / FMath::Max(Listed.Num(), 1), 38.f, 62.f);
	const bool bTwoLines = RowH >= 46.f;
	const int32 Fits = FMath::Max(FMath::FloorToInt32(ListH / RowH), 1);
	static float First = 0.f;
	const int32 Follow = Listed.IndexOfByKey(Ship.MapHover() >= 0 ? Ship.MapHover() : Ship.Destination());
	const float Last = static_cast<float>(FMath::Max(Listed.Num() - Fits, 0));
	if (Follow >= 0) { First = FMath::Clamp(First, static_cast<float>(Follow + 2 - Fits), static_cast<float>(FMath::Max(Follow - 1, 0))); }
	First = FMath::Clamp(First, 0.f, Last);
	if (Last > 0.f)
	{
		SpaceHudArt::Round(Paint, ListX + ListW + 21.f, Y, 3.f, Fits*RowH, 1.5f, FLinearColor(.85f, .92f, 1.f, .08f));
		SpaceHudArt::Round(Paint, ListX + ListW + 21.f, Y + Fits*RowH*First/Listed.Num(), 3.f, Fits*RowH*Fits/Listed.Num(), 1.5f, FLinearColor(.85f, .92f, 1.f, .46f));
	}
	float RowY = Y;
	for (int32 Row = FMath::RoundToInt32(First); Row < Listed.Num() && Row < FMath::RoundToInt32(First) + Fits; ++Row)
	{
		const int32 Index = Listed[Row];
		const FSpacePlace& Place = System.Place(Index);
		const bool bTarget = Index == Ship.Destination();
		const bool bHover = Index == Ship.MapHover();
		if (bTarget || bHover) { Mark(RowY, RowH, bTarget); }
		const float TextY = RowY + (bTwoLines ? RowH * 0.5f - 23.f : RowH * 0.5f - 13.f);
		const FString Called = SpaceUi::Proper(Place.Name), Away = Metres(FMath::Max(planet::length(Place.CentreM - Here) - Place.RadiusM, 0.0));
		// (A long name is set a little smaller, clear of its distance.)
		const float Room = ListW - Paint.Measure(Away, 19.f, FP::Medium) - 18.f;
		Paint.Text(Called, ListX, TextY, FMath::Clamp(21.f*Room/FMath::Max(Paint.Measure(Called, 21.f, FP::Medium), 1.f), 15.f, 21.f), bTarget ? Bright : Plain, FP::Left, FP::Medium);
		Paint.Text(Away, ListX + ListW, TextY + 1.f, 19.f, bTarget ? Amber : Plain, FP::Right, FP::Medium);
		if (bTwoLines)
		{
			Paint.Text(Place.What + (Place.bServices ? TEXT("  ·  port") : TEXT("")), ListX, TextY + 26.f, 16.f, Quiet);
		}
		else if (Place.bServices)
		{
			Paint.Disc(ListX - 9.f, RowY + RowH * 0.5f, 2.5f, Lit);
		}
		Paint.Rect(ListX, RowY + RowH - 1.f, ListW, 1.f, Fade(Hair, .55f));
		RowY += RowH;
	}
	}

	// The foot: what the cursor is on, the destination, and the keys.
	const float FootY = Y + MapH + 24.f;
	FString Under;
	if (View == EView::Galaxy)
	{
		if (Chart.Stars.IsValidIndex(Ship.MapHoverStar()))
		{
			Under = SpaceUi::Proper(Chart.Stars[Ship.MapHoverStar()].Name) + TEXT("  ·  ") + Chart.Stars[Ship.MapHoverStar()].Note;
		}
		else if (Chart.Stars.IsValidIndex(Chart.Route))
		{
			Under = FString::Printf(TEXT("Bound for %s, %d lanes"), *SpaceUi::Proper(Chart.Stars[Chart.Route].Name), FMath::Max(Chart.Path.Num() - 1, 0));
		}
	}
	else if (Ship.MapHover() >= 0)
	{
		Under = SpaceUi::Proper(System.Place(Ship.MapHover()).Name) + TEXT("  ·  ") + System.Place(Ship.MapHover()).What;
	}
	else if (View == EView::Surface)
	{
		const FVector2D C = Ship.MapCursor();
		Under = FSpaceSystem::DegreesText(FVector2D(C.X * 90.0, C.Y * 90.0)) + TEXT("  ·  click to mark");
	}
	Paint.Text(Under, X, FootY, 21.f, Bright, FP::Left, FP::Medium);
	if (Ship.HasDestination())
	{
		FLinearColor Colour;
		const FString Drive = DriveWords(Ship, Colour);
		// A jump goes by way of orbit: for a place over the next hill that is the long way round, and worth saying.
		const double Straight = Ship.DestinationDistanceM();
		const FString Way = Straight < 60000. && Ship.JumpDistanceM() > Straight * 3.
			? FString::Printf(TEXT("%s away, near enough to fly"), *Metres(Straight))
			: FString::Printf(TEXT("jump %s, %.0f%% of fuel"), *Metres(Ship.JumpDistanceM()), Ship.JumpCost() * 100.0);
		Paint.Text(FString::Printf(TEXT("%s  ·  %s  ·  %s"), *SpaceUi::Proper(Ship.DestinationName()), *Way, *SpaceUi::Sentence(Drive)),
			X + MapW, FootY, 20.f, Amber, FP::Right, FP::Medium);
	}
	float KeyX = X;
	const float KeyY = H - 78.f;
	KeyX += SpaceUi::Key(Paint, TEXT("Click"), TEXT("set destination"), KeyX, KeyY, 0.92f) + 30.f;
	KeyX += SpaceUi::Key(Paint, TEXT("↑ ↓"), TEXT("step through places"), KeyX, KeyY, 0.92f) + 30.f;
	KeyX += SpaceUi::Key(Paint, TEXT("Tab"), TEXT("next view"), KeyX, KeyY, 0.92f) + 30.f;
	KeyX += SpaceUi::Key(Paint, TEXT("J"), TEXT("jump"), KeyX, KeyY, 0.92f) + 30.f;
	SpaceUi::Key(Paint, TEXT("M"), TEXT("close"), KeyX, KeyY, 0.92f);
}

void SpaceInstruments::Display(const FSpacePaint& Paint, const ASpaceShip& Ship, const int32 Which)
{
	Paint.Rect(0.f, 0.f, DisplayW, DisplayH, Dark);
	if (!Ship.StarSystem())
	{
		return;
	}
	if (Which == 0)
	{
		NavigationDisplay(Paint, Ship);
	}
	else if (Which == 1)
	{
		SituationDisplay(Paint, Ship);
	}
	else
	{
		SystemsDisplay(Paint, Ship);
	}
}

namespace SpaceMfdDetail
{
	// The panel has its own emissive budget. Keep broad surfaces dark
	// enough to retain the much smaller lettering under daylight tonemapping.
	const FLinearColor MfdBg(.001f, .003f, .008f);
	const FLinearColor MfdBarBg(.004f, .009f, .016f);
	const FLinearColor MfdLine(.018f, .048f, .067f);
	const FLinearColor MfdNominal(.082f, .546f, .75f);
	const FLinearColor MfdActive(.736f, .834f, .911f);
	const FLinearColor MfdCaution(.89f, .353f, .048f);
	const FLinearColor MfdFault(.91f, .099f, .051f);
	const FLinearColor MfdGreen(.064f, .698f, .341f);
	const FLinearColor MfdDim(.142f, .263f, .337f);
	const FLinearColor MfdOffline(.072f, .11f, .14f);

	FLinearColor MfdTint(const FLinearColor& Accent, const float Intensity)
	{
		return FLinearColor(Accent.R * Intensity, Accent.G * Intensity, Accent.B * Intensity);
	}

	void MfdTray(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H,
		const FLinearColor& Accent)
	{
		Paint.Rect(X, Y, W, H, MfdBarBg);
		Paint.Rect(X, Y, W, 2.f, MfdLine);
		Paint.Rect(X, Y, 68.f, 3.f, MfdTint(Accent, .70f));
		Paint.Rect(X, Y + H - 2.f, W, 2.f, MfdLine);
	}

	void MfdFitLabel(const FSpacePaint& Paint, const FString& Label, const float X, const float Y, const float W,
		const float H, const float Size, const FLinearColor& Colour, const FSpacePaint::EAlign Align = FSpacePaint::Centre)
	{
		constexpr int32 Tracking = 36;
		const float Needed = Paint.Measure(Label, Size, FSpacePaint::Bold, Tracking);
		const float FontSize = Size * FMath::Min(1.f, W / FMath::Max(Needed, 1.f));
		const float Left = Align == FSpacePaint::Left ? X : Align == FSpacePaint::Right ? X+W : X+.5f*W;
		Paint.Text(Label, Left, Y + H*.5f - FontSize*.58f, FontSize, Colour, Align, FSpacePaint::Bold, Tracking);
	}

	enum class EPlan { Status, Thermal, Survey };
	void MfdPlan(const FSpacePaint& Paint,const FSpaceMfdTelemetry& Tel,float X,float Y,float Span,
		const FLinearColor& Colour,EPlan Mode=EPlan::Status);
	void DrawLandingSurvey(const FSpacePaint& Paint,const FSpaceMfdTelemetry& Tel);

#include "SpaceWyvernDisplay.inl"

	void AddMfdButton(
		const FSpaceMfdTelemetry& Tel, const FSpacePaint* Paint,
		TArray<FSpaceScreenButton>& OutButtons,
		const FString& Id,
		const FString& Label,
		const float X,
		const float Y,
		const float W,
		const float H,
		const FLinearColor& Accent,
		const bool bEnabled,
		const bool bActive,
		const bool bHovered,
		TFunction<void()> OnClick,
		int32 PageIndex = INDEX_NONE)
	{
		FSpaceScreenButton Btn;
		Btn.Id = Id;
		Btn.Label = Label;
		Btn.RectPx = FBox2D(FVector2D(X, Y), FVector2D(X + W, Y + H));
		Btn.RectUV = FBox2D(
			FVector2D(X / SpaceInstruments::DisplayW, Y / SpaceInstruments::DisplayH),
			FVector2D((X + W) / SpaceInstruments::DisplayW, (Y + H) / SpaceInstruments::DisplayH));
		Btn.bEnabled = bEnabled;
		Btn.bActive = bActive;
		Btn.OnClick = MoveTemp(OnClick);
		OutButtons.Add(MoveTemp(Btn));

		if (!Paint || !Paint->Canvas)
		{
			return;
		}
		const bool bTab=Id.StartsWith(TEXT("mfd_tab_"));
		if (Tel.bWyvernFaceplate)
		{
			Panorama::Control(*Paint,Tel,PageIndex,Label,X,Y,W,H,Accent,bEnabled,bActive,bHovered);
			return;
		}
		if (bTab)
		{
			const FLinearColor& Ink = bHovered ? MfdActive : bActive ? MfdCaution : MfdDim;
			Paint->Rect(X, Y, W, H, bActive || bHovered ? MfdTint(Ink, .064f) : MfdBarBg);
			Paint->Rect(X, Y+H, W, bActive ? 5.f : 2.f, bHovered || bActive ? Ink : MfdLine);
			MfdFitLabel(*Paint, Label, X+5.f, Y, W-10.f, H, 21.f, Ink);
			return;
		}
		const FLinearColor& Col = !bEnabled ? MfdOffline : bHovered ? MfdActive : Accent;
		const FLinearColor& Words = !bEnabled ? MfdOffline : (bActive || bHovered) ? MfdActive : MfdDim;
		const float Brightness = !bEnabled ? .012f : bHovered ? .070f : bActive ? .046f : .024f;
		Paint->Rect(X, Y, W, H, MfdTint(Col, Brightness));
		Paint->Frame(X, Y, W, H, bHovered ? Col : bActive ? MfdTint(Col, .32f) : MfdLine, bHovered ? 3.f : 1.5f);
		Paint->Rect(X, Y+2.f, 5.f, H-4.f, bActive || bHovered ? Col : MfdLine);
		FString Title, Reading;
		if (Label.Split(TEXT(": "), &Title, &Reading))
		{
			if (W > 320.f)
			{
				const float NameW = FMath::Clamp(Paint->Measure(Title, 19.f, FSpacePaint::Bold, 36), W*.27f, W*.55f);
				MfdFitLabel(*Paint, Title, X+26.f, Y, NameW, H, 19.f, Words, FSpacePaint::Left);
				MfdFitLabel(*Paint, Reading, X+44.f+NameW, Y, W-72.f-NameW, H, 21.f, Col, FSpacePaint::Right);
			}
			else
			{
				MfdFitLabel(*Paint, Title, X+19.f, Y+6.f, W-34.f, H*.37f, 15.f, Words, FSpacePaint::Left);
				MfdFitLabel(*Paint, Reading, X+18.f, Y+H*.42f, W-34.f, H*.46f, 22.f, Col, FSpacePaint::Left);
			}
			return;
		}
		MfdFitLabel(*Paint, Label.ToUpper(), X+15.f, Y, W-27.f, H, H > 72.f ? 22.f : 19.f, bEnabled ? MfdActive : Words);
	}

	void DrawPowerPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		// The cursor is a weighted blend of the three bus allocations.
		const FVector2D VEng(260.f, 188.f);
		const FVector2D VWep(106.f, 365.f);
		const FVector2D VShd(414.f, 365.f);
		const float TotalPips = static_cast<float>(FMath::Max(Tel.PowerPips[0] + Tel.PowerPips[1] + Tel.PowerPips[2], 1));
		const float WEng = static_cast<float>(Tel.PowerPips[0]) / TotalPips;
		const float WWep = static_cast<float>(Tel.PowerPips[1]) / TotalPips;
		const float WShd = static_cast<float>(Tel.PowerPips[2]) / TotalPips;
		const FVector2D CursorPt = VEng * WEng + VWep * WWep + VShd * WShd;

		const bool bPanel=Tel.bWyvernFaceplate;
		if (Paint && Paint->Canvas && bPanel)
		{
			Panorama::Drive(*Paint,Tel);
		}
		else if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 474.f, 520.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("POWER ROUTING"), 40.f, 106.f, 16.f, MfdDim);
			Paint->Text(FString::Printf(TEXT("%d UNITS"), FMath::RoundToInt(TotalPips)), 475.f, 106.f,
				16.f, MfdNominal, FSpacePaint::Right, FSpacePaint::Mono);
			Paint->Triangle(VEng, VWep, VShd,
				MfdTint(MfdNominal, .057f), MfdTint(MfdCaution, .045f), MfdTint(MfdGreen, .054f));
			const FVector2D Vertices[] = {VEng,VWep,VShd};
			const FLinearColor Accents[] = {MfdNominal,MfdCaution,MfdGreen};
			const TCHAR* Buses[] = {TEXT("ENG"), TEXT("WEP"), TEXT("SHD")};
			for (int32 Bus = 0; Bus < 3; ++Bus)
			{
				const FVector2D& V = Vertices[Bus];
				const FVector2D& EndA = Vertices[(Bus+1)%3];
				const FVector2D& EndB = Vertices[(Bus+2)%3];
				for (int32 Unit = 1; Unit < 6; ++Unit)
				{
					const double Fraction = Unit / 6.;
					Paint->Line(V+(EndA-V)*Fraction, V+(EndB-V)*Fraction, MfdLine, 1.5f);
				}
				Paint->Line(V, EndA, MfdDim, 2.f);
				Paint->Line(V, CursorPt, Accents[Bus], 2.2f);
				Paint->Disc(V.X, V.Y, 5.f, Accents[Bus]);
				const float Left = static_cast<float>(V.X) - 48.f;
				const float Top = Bus == 0 ? 137.f : 379.f;
				Paint->Text(FString::Printf(TEXT("%s  %d"), Buses[Bus], Tel.PowerPips[Bus]), Left+48.f, Top,
					20.f, Accents[Bus], FSpacePaint::Centre, FSpacePaint::Bold);
				for (int32 Pip = 0; Pip < 4; ++Pip)
				{
					Paint->Rect(Left+25.f*Pip, Top+28.f, 21.f, 6.f, Pip < Tel.PowerPips[Bus] ? Accents[Bus] : MfdLine);
				}
			}
			Paint->Disc(CursorPt.X, CursorPt.Y, 14.f, MfdBg);
			Paint->Arc(CursorPt.X, CursorPt.Y, 14.f, MfdActive, 2.5f);
			Paint->Disc(CursorPt.X, CursorPt.Y, 6.f, MfdActive);
		}

		// Both installations use the same physical preset positions.
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_pwr_eng_max"), bPanel ? TEXT("PROPULSION: 4 / 1 / 1") : TEXT("ENG MAX (4/1/1)"),
			42.f,444.f,212.f,64.f,MfdNominal,true,Tel.PowerPips[0]>=4,HoveredId==TEXT("mfd_pwr_eng_max"),
			[Cmd]() { if (Cmd.SetPowerTriangle) { Cmd.SetPowerTriangle(4, 1, 1); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_pwr_wep_max"), bPanel ? TEXT("WEAPONS: 1 / 4 / 1") : TEXT("WEP MAX (1/4/1)"),
			268.f,444.f,212.f,64.f,bPanel ? MfdNominal : MfdCaution,true,Tel.PowerPips[1]>=4,HoveredId==TEXT("mfd_pwr_wep_max"),
			[Cmd]() { if (Cmd.SetPowerTriangle) { Cmd.SetPowerTriangle(1, 4, 1); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_pwr_shd_max"), bPanel ? TEXT("SHIELDS: 1 / 1 / 4") : TEXT("SHD MAX (1/1/4)"),
			42.f,524.f,212.f,64.f,bPanel ? MfdNominal : MfdGreen,true,Tel.PowerPips[2]>=4,HoveredId==TEXT("mfd_pwr_shd_max"),
			[Cmd]() { if (Cmd.SetPowerTriangle) { Cmd.SetPowerTriangle(1, 1, 4); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_pwr_balanced"), bPanel ? TEXT("BALANCED: 2 / 2 / 2") : TEXT("BALANCED (2/2/2)"),
			268.f,524.f,212.f,64.f,MfdActive,true,
			(Tel.PowerPips[0] == 2 && Tel.PowerPips[1] == 2 && Tel.PowerPips[2] == 2),
			HoveredId == TEXT("mfd_pwr_balanced"),
			[Cmd]() { if (Cmd.SetPowerTriangle) { Cmd.SetPowerTriangle(2, 2, 2); } });

		// Right pane: Master Subsystem Breakers
		if (!bPanel && Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 522.f, 92.f, 478.f, 520.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("MAIN BREAKERS"), 540.f, 106.f, 16.f, MfdDim);
			const bool bPowered = Tel.bPowerPlantOnline && Tel.bEnginesOnline;
			Paint->Text(bPowered ? TEXT("READY") : TEXT("CHECK POWER"), 974.f, 106.f,
				16.f, bPowered ? MfdGreen : MfdCaution, FSpacePaint::Right, FSpacePaint::Mono);
			Paint->Text(TEXT("P   RESTART POWER AND ENGINES"), 546.f, 573.f,
				14.f, MfdDim, FSpacePaint::Left, FSpacePaint::Mono);
		}
		const float BX = bPanel ? 526.f : 544.f;
		const float BW = bPanel ? 465.f : 434.f;
		const float BH = bPanel ? 60.f : 86.f;
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_brk_powerplant"),
			Tel.bPowerPlantOnline ? TEXT("POWER PLANT: ONLINE") : TEXT("POWER PLANT: OFFLINE"),
			BX, bPanel ? 336.f : 146.f, BW, BH, Tel.bPowerPlantOnline ? MfdGreen : MfdFault, true, Tel.bPowerPlantOnline,
			HoveredId == TEXT("mfd_brk_powerplant"),
			[Cmd, Cur = Tel.bPowerPlantOnline]() { if (Cmd.SetPowerPlant) { Cmd.SetPowerPlant(!Cur); } });

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_brk_engines"),
			Tel.bEnginesOnline ? TEXT("MAIN THRUSTERS: ONLINE") : TEXT("MAIN THRUSTERS: STANDBY"),
			BX, bPanel ? 406.f : 252.f, BW, BH, Tel.bEnginesOnline ? MfdNominal : MfdCaution, true, Tel.bEnginesOnline,
			HoveredId == TEXT("mfd_brk_engines"),
			[Cmd, Cur = Tel.bEnginesOnline]() { if (Cmd.SetEngines) { Cmd.SetEngines(!Cur); } });

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_brk_shields"),
			Tel.bShieldsOnline ? TEXT("SHIELD GENERATOR: ONLINE") : TEXT("SHIELD GENERATOR: OFF"),
			BX, bPanel ? 476.f : 358.f, BW, BH, Tel.bShieldsOnline ? MfdGreen : MfdOffline, true, Tel.bShieldsOnline,
			HoveredId == TEXT("mfd_brk_shields"),
			[Cmd, Cur = Tel.bShieldsOnline]() { if (Cmd.SetShields) { Cmd.SetShields(!Cur); } });

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_brk_weapons"),
			Tel.bWeaponsOnline ? TEXT("WEAPONS BUS: ARMED") : TEXT("WEAPONS BUS: SAFE"),
			BX, bPanel ? 546.f : 464.f, BW, BH, Tel.bWeaponsOnline ? MfdCaution : MfdOffline, true, Tel.bWeaponsOnline,
			HoveredId == TEXT("mfd_brk_weapons"),
			[Cmd, Cur = Tel.bWeaponsOnline]() { if (Cmd.SetWeapons) { Cmd.SetWeapons(!Cur); } });
	}

	void MfdPlan(const FSpacePaint& Paint, const FSpaceMfdTelemetry& Tel, const float X, const float Y,
		const float Span, const FLinearColor& Colour, const EPlan Mode)
	{
		if (!Tel.HullRegistry.Contains(TEXT("WYVERN")))
		{
			SpaceUi::Glyph(Paint, TEXT("ship"), X-Span*.5f, Y-Span*.5f, Span, Colour, 2.5f);
			return;
		}
		// Planform traced from the projected skin. Keep the same metre
		// stations in STS, SHD, HEAT and the field clearance soundings.
		const float Scale = Span/24.f;
		const bool bThermal = Mode==EPlan::Thermal;
		const float Ramp = Tel.bEntryMonitoring ? Tel.RampTravel01 : Tel.bRampOpen ? 1.f : 0.f;
		const auto Hatch = Ramp>.001f ? MfdCaution : Colour;
		const float Toe = FMath::Lerp(-7.52f,static_cast<float>(spaceflight::leg::RampToeM.x),Ramp);
		for (float Sign : {-1.f, 1.f})
		{
			const auto P = [X, Y, Scale, Sign](const float Fwd, const float Across)
			{
				return FVector2D(X+Scale*Sign*Across, Y-Scale*(Fwd-2.f));
			};
			const FVector2D Edge[] = {
				P(10.62f,0.f), P(10.6f,.52f), P(10.44f,.9f), P(10.18f,1.3f), P(9.27f,1.68f), P(7.97f,1.95f), P(5.1f,2.64f),
				P(5.48f,3.04f), P(4.82f,4.93f), P(4.f,5.08f), P(.32f,7.03f),
				P(-3.21f,10.73f), P(-4.31f,11.18f), P(-8.33f,11.09f), P(-6.88f,10.23f),
				P(-5.68f,5.09f), P(-7.12f,5.04f), P(-10.74f,5.f), P(-10.74f,3.09f),
				P(-7.65f,2.91f), P(-7.47f,1.21f)
			};
			const bool bGlassPlan=Tel.bWyvernFaceplate && (Mode==EPlan::Status || bThermal);
			if (bGlassPlan)
			{
				// Composite the inboard skin first. The nacelles overlap
				// the wing roots, leaving a dark break at the saddle.
				const auto& Skin=Panorama::Track;
				const auto& Shoulder=Panorama::Dusk;
				const auto& Recess=Panorama::Seat;
				const auto& Strike=Panorama::Ice;
				const auto Glint=MfdTint(Panorama::Core,.41f);
				Paint.Triangle(P(10.6f,0.f),P(10.18f,1.2f),P(5.f,0.f),Skin);
				Paint.Triangle(P(10.18f,1.2f),P(5.f,2.55f),P(5.f,0.f),Skin);
				Paint.Triangle(P(5.f,2.55f),P(-7.5f,2.89f),P(-7.5f,0.f),Skin);
				Paint.Triangle(P(5.f,0.f),P(5.f,2.55f),P(-7.5f,0.f),Skin);
				Paint.Triangle(P(10.4f,.3f),P(6.1f,2.04f),P(9.f,.81f),Glint);
				Paint.Triangle(P(9.5f,.12f),P(5.77f,1.36f),P(5.77f,.12f),Shoulder);
				Paint.Line(P(4.65f,.9f),P(-6.72f,.9f),Glint,1.6f);
				Paint.Line(P(1.65f,0.f),P(1.65f,2.5f),MfdDim,1.6f);
				Paint.Line(P(-4.05f,0.f),P(-4.05f,2.5f),MfdDim,1.6f);
				Paint.Triangle(P(4.f,5.1f),P(-4.28f,11.12f),P(-5.58f,5.1f),Shoulder);
				Paint.Triangle(P(-5.58f,5.1f),P(-4.28f,11.12f),P(-7.02f,11.12f),Skin);
				Paint.Line(P(1.9f,5.1f),P(-4.38f,10.68f),Glint,1.7f);
				Paint.Line(P(-1.97f,7.f),P(-5.87f,7.4f),Skin,1.5f);
				Paint.Line(P(-4.21f,5.4f),P(-5.39f,9.8f),Recess,2.1f);
				Paint.Line(P(-5.99f,10.63f),P(-4.51f,10.63f),Sign<0 ? MfdCaution : Panorama::Teal,2.1f);
				Paint.Line(P(4.8f,3.89f),P(-9.82f,3.93f),Recess,9.f);
				Paint.Line(P(4.32f,3.67f),P(-8.7f,3.73f),Glint,4.f);
				Paint.Line(P(4.13f,3.f),P(4.13f,4.83f),Strike,2.2f);
				for (int32 Slat=0; Slat<3; ++Slat)
				{
					const float Forward=-3.97f-Slat*.93f;
					Paint.Line(P(Forward,3.07f),P(Forward-.21f,4.78f),Skin,1.8f);
				}
			}
			else
			{
				const auto Fill=MfdTint(Colour,.16f);
				Paint.Triangle(P(3.81f,5.1f),P(-4.28f,11.12f),P(-5.58f,5.1f),Fill);
				Paint.Triangle(P(-5.58f,5.1f),P(-4.28f,11.12f),P(-7.02f,11.12f),Fill);
				Paint.Triangle(P(9.72f,.1f),P(5.77f,1.36f),P(5.77f,.1f),MfdTint(MfdNominal,.48f));
				Paint.Triangle(P(4.77f,4.89f),P(4.91f,2.89f),P(-9.06f,4.24f),Fill);
			}
			for (int32 I = 1; I < UE_ARRAY_COUNT(Edge); ++I)
			{
				Paint.Line(Edge[I-1], Edge[I], Colour, 1.8f);
			}
			Paint.Line(P(4.41f,4.93f),P(-5.7f,4.93f),MfdTint(Colour,.65f),1.5f);
			Paint.Line(P(4.71f,2.57f),P(-6.87f,2.57f),MfdDim,1.4f);
			Paint.Line(P(9.72f,0.f),P(5.77f,1.36f),MfdNominal,1.5f);
			Paint.Line(P(5.77f,1.36f),P(5.77f,0.f),MfdNominal,1.4f);
			Paint.Line(P(-7.47f,1.21f),P(Toe,1.21f),Hatch,1.8f);
			Paint.Line(P(Toe,1.21f),P(Toe,0.f),Hatch,2.3f);
			const float Load=Tel.bEnginesOnline ? Tel.DriveLoad01 : 0.f;
			Paint.Line(P(-10.26f,3.29f),P(-10.26f,4.79f),Tel.bEnginesOnline ? MfdNominal : MfdOffline,2.6f+4.1f*Load);
			const float Extension = Tel.Radiator01[Sign<0.f ? 0 : 1];
			const auto Cold = Extension>.12f ? MfdNominal : MfdDim;
			const float Reach = 5.17f+2.63f*FMath::Cos(FMath::DegreesToRadians(51.7f-31.9f*Extension));
			const auto Fin = bThermal ? Cold : MfdTint(Colour,.57f+.39f*Extension);
			Paint.Triangle(P(-6.27f,5.17f),P(-8.61f,Reach),P(-10.67f,Reach),Fin);
			Paint.Triangle(P(-6.27f,5.17f),P(-8.54f,5.17f),P(-10.67f,Reach),Fin);
			if (bThermal)
			{
				Paint.Line(P(-6.8f,5.17f),P(-8.38f,5.17f),MfdCaution,3.5f);
				Paint.Line(P(4.48f,3.f),P(4.48f,4.52f),Tel.Intake01>.12f ? MfdNominal : MfdDim,3.f);
				Paint.Line(P(3.6f-1.7f*Tel.Intake01,3.f),P(3.6f-1.7f*Tel.Intake01,4.52f),MfdNominal,2.f);
				const auto Hot = Tel.ExchangerHeat01>.25f ? MfdCaution : MfdNominal;
				Paint.Line(P(1.f,3.76f),P(-6.8f,3.76f),MfdTint(Hot,.24f),6.f);
				Paint.Line(P(-6.8f+7.8f*Tel.ExchangerHeat01,3.76f),P(-6.8f,3.76f),Hot,4.5f);
			}
		}
		const float Gear = Tel.bEntryMonitoring ? Tel.GearTravel01 : Tel.bGearDown ? 1.f : 0.f;
		if (Gear>.001f && Mode==EPlan::Status)
		{
			for (const auto& Leg : spaceflight::leg::StationM)
			{
				const float U=X+Scale*static_cast<float>(Leg.y);
				const float V=Y-Scale*static_cast<float>(Leg.x-2.);
				Paint.Disc(U,V,4.77f,MfdBg);
				Paint.Disc(U,V,1.66f+2.15f*Gear,Tel.bGearDown ? MfdGreen : MfdCaution);
			}
		}
	}

	void DrawShieldsPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 474.f, 520.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("4-QUADRANT SHIELD EMITTERS"), 40.f, 106.f, 14.f, MfdDim);
			const float CX = 260.f;
			const float CY = 340.f;
			MfdPlan(*Paint, Tel, CX, CY, 146.f, MfdNominal);
			// Fore, Aft, Port, Stbd arcs
			Paint->Arc(CX, CY, 114.f, SpaceUi::Health(Tel.ShieldFaces[0]), 7.f, -42.f, 42.f);
			Paint->Arc(CX, CY, 114.f, SpaceUi::Health(Tel.ShieldFaces[1]), 7.f, 138.f, 222.f);
			Paint->Arc(CX, CY, 114.f, SpaceUi::Health(Tel.ShieldFaces[2]), 7.f, 228.f, 312.f);
			Paint->Arc(CX, CY, 114.f, SpaceUi::Health(Tel.ShieldFaces[3]), 7.f, 48.f, 132.f);
			Paint->Text(FString::Printf(TEXT("FORE %.0f%%"), Tel.ShieldFaces[0] * 100.f), CX, CY - 154.f, 16.f, SpaceUi::Health(Tel.ShieldFaces[0]), FSpacePaint::Centre, FSpacePaint::Bold);
			Paint->Text(FString::Printf(TEXT("AFT %.0f%%"), Tel.ShieldFaces[1] * 100.f), CX, CY + 132.f, 16.f, SpaceUi::Health(Tel.ShieldFaces[1]), FSpacePaint::Centre, FSpacePaint::Bold);
			Paint->Text(FString::Printf(TEXT("PORT %.0f%%"), Tel.ShieldFaces[2] * 100.f), CX - 172.f, CY - 8.f, 14.f, SpaceUi::Health(Tel.ShieldFaces[2]), FSpacePaint::Centre, FSpacePaint::Bold);
			Paint->Text(FString::Printf(TEXT("STBD %.0f%%"), Tel.ShieldFaces[3] * 100.f), CX + 172.f, CY - 8.f, 14.f, SpaceUi::Health(Tel.ShieldFaces[3]), FSpacePaint::Centre, FSpacePaint::Bold);

			MfdTray(*Paint, 522.f, 92.f, 478.f, 520.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("DIRECTIONAL HARDENING"), 540.f, 106.f, 14.f, MfdDim);
		}

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_fore"), TEXT("BOOST FORE"),
			544.f, 146.f, 434.f, 66.f, MfdNominal, Tel.bShieldsOnline, false, HoveredId == TEXT("mfd_shd_fore"),
			[Cmd]() { if (Cmd.BoostShieldFace) { Cmd.BoostShieldFace(0); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_port"), TEXT("BOOST PORT"),
			544.f, 228.f, 208.f, 66.f, MfdNominal, Tel.bShieldsOnline, false, HoveredId == TEXT("mfd_shd_port"),
			[Cmd]() { if (Cmd.BoostShieldFace) { Cmd.BoostShieldFace(2); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_stbd"), TEXT("BOOST STBD"),
			770.f, 228.f, 208.f, 66.f, MfdNominal, Tel.bShieldsOnline, false, HoveredId == TEXT("mfd_shd_stbd"),
			[Cmd]() { if (Cmd.BoostShieldFace) { Cmd.BoostShieldFace(3); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_aft"), TEXT("BOOST AFT"),
			544.f, 310.f, 434.f, 66.f, MfdNominal, Tel.bShieldsOnline, false, HoveredId == TEXT("mfd_shd_aft"),
			[Cmd]() { if (Cmd.BoostShieldFace) { Cmd.BoostShieldFace(1); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_reset"), TEXT("RESET BALANCED FACINGS"),
			544.f, 396.f, 434.f, 70.f, MfdGreen, Tel.bShieldsOnline, false, HoveredId == TEXT("mfd_shd_reset"),
			[Cmd]() { if (Cmd.BoostShieldFace) { Cmd.BoostShieldFace(-1); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_shd_toggle"),
			Tel.bShieldsOnline ? TEXT("SHIELD ARRAY: ONLINE") : TEXT("SHIELD ARRAY: STANDBY"),
			544.f, 484.f, 434.f, 74.f, Tel.bShieldsOnline ? MfdGreen : MfdFault, true, Tel.bShieldsOnline,
			HoveredId == TEXT("mfd_shd_toggle"),
			[Cmd, Cur = Tel.bShieldsOnline]() { if (Cmd.SetShields) { Cmd.SetShields(!Cur); } });
	}

	void DrawWeaponsPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 976.f, 190.f, MfdCaution);
			SpaceUi::Label(*Paint, TEXT("ORDNANCE & TURRET FIRE CONTROL"), 44.f, 108.f, 14.f, MfdDim);
			SpaceUi::Label(*Paint, FString::Printf(TEXT("GUN THERMAL LOAD  %.0f%%"), Tel.GunHeat01 * 100.f), 44.f, 148.f, 15.f, MfdCaution);
			SpaceUi::Meter(*Paint, 44.f, 174.f, 920.f, 18.f, Tel.GunHeat01, Tel.GunHeat01 > 0.78f ? MfdFault : MfdCaution, 28);
			Paint->Text(
				FString::Printf(TEXT("ACTIVE GROUP: G%d   |   TURRETS: %s   |   BUS: %s"),
					Tel.ActiveFireGroup + 1,
					Tel.bTurretsAiMode ? TEXT("AI POINT-DEFENSE") : TEXT("MANUAL SLAVED"),
					Tel.bWeaponsOnline ? TEXT("ARMED") : TEXT("SAFE")),
				44.f, 220.f, 18.f, MfdActive, FSpacePaint::Left, FSpacePaint::Bold);
		}

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_wep_grp1"), TEXT("SELECT FIRE GROUP 1 (PRIMARY)"),
			24.f, 308.f, 474.f, 84.f, MfdCaution, Tel.bWeaponsOnline, Tel.ActiveFireGroup == 0,
			HoveredId == TEXT("mfd_wep_grp1"),
			[Cmd]() { if (Cmd.SetFireGroup) { Cmd.SetFireGroup(0); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_wep_grp2"), TEXT("SELECT FIRE GROUP 2 (HEAVY / SALVO)"),
			526.f, 308.f, 474.f, 84.f, MfdCaution, Tel.bWeaponsOnline, Tel.ActiveFireGroup == 1,
			HoveredId == TEXT("mfd_wep_grp2"),
			[Cmd]() { if (Cmd.SetFireGroup) { Cmd.SetFireGroup(1); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_wep_turret_mode"),
			Tel.bTurretsAiMode ? TEXT("TURRETS: AI AUTO-TRACK") : TEXT("TURRETS: MANUAL GUNNERY"),
			24.f, 414.f, 474.f, 84.f, MfdNominal, true, Tel.bTurretsAiMode,
			HoveredId == TEXT("mfd_wep_turret_mode"),
			[Cmd, Cur = Tel.bTurretsAiMode]() { if (Cmd.SetTurretAiMode) { Cmd.SetTurretAiMode(!Cur); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_wep_master"),
			Tel.bWeaponsOnline ? TEXT("MASTER ARM: ARMED") : TEXT("MASTER ARM: SAFE"),
			526.f, 414.f, 474.f, 84.f, Tel.bWeaponsOnline ? MfdFault : MfdOffline, true, Tel.bWeaponsOnline,
			HoveredId == TEXT("mfd_wep_master"),
			[Cmd, Cur = Tel.bWeaponsOnline]() { if (Cmd.SetWeapons) { Cmd.SetWeapons(!Cur); } });
	}

	void DrawWyvernHeat(const FSpacePaint* Paint, const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd, const FString& HoveredId, TArray<FSpaceScreenButton>& OutButtons)
	{
		const bool bReady = Tel.bPowerPlantOnline && Tel.bEnginesOnline && Tel.bAtHelm;
		const bool bRapid = Tel.bRapidCooling;
		const auto Pump = !bReady ? MfdOffline : bRapid ? MfdGreen : MfdNominal;
		const auto Core = Tel.CoreHeat01>.75f ? MfdFault : MfdCaution;
		if (Paint && Paint->Canvas && Tel.bWyvernFaceplate)
		{
			Panorama::Thermal(*Paint,Tel,bReady);
		}
		else if (Paint && Paint->Canvas)
		{
			using FP = FSpacePaint;
			MfdTray(*Paint,24.f,92.f,476.f,326.f,Pump);
			MfdTray(*Paint,522.f,92.f,478.f,326.f,Tel.CoreHeat01>.75f ? MfdFault : MfdNominal);
			SpaceUi::Label(*Paint,TEXT("FLOW PATH"),44.f,109.f,16.f,MfdDim);
			const bool bAtmosphere = Tel.AirMach>.0f;
			Paint->Text(bAtmosphere ? FString::Printf(TEXT("M  %.2f"),Tel.AirMach) : FString(TEXT("NO FLOW")),
				479.f,107.f,19.f,MfdActive,FP::Right,FP::Mono);
			MfdPlan(*Paint,Tel,154.f,249.f,216.f,MfdActive,EPlan::Thermal);
			const auto Needle = [&](float Y, const TCHAR* Name, float Level, const FLinearColor& Ink)
			{
				SpaceUi::Label(*Paint,Name,285.f,Y,14.f,MfdDim);
				Paint->Text(FString::Printf(TEXT("%.0f%%"),Level*100.f),478.f,Y-3.f,19.f,Ink,FP::Right,FP::Mono);
				SpaceUi::Meter(*Paint,285.f,Y+24.f,193.f,8.f,Level,Ink,12);
			};
			Needle(151.f,TEXT("INTAKE"),Tel.Intake01,MfdNominal);
			Needle(206.f,TEXT("RAD  L"),Tel.Radiator01[0],MfdNominal);
			Needle(261.f,TEXT("RAD  R"),Tel.Radiator01[1],MfdNominal);
			Needle(316.f,TEXT("COIL"),Tel.ExchangerHeat01,Tel.ExchangerHeat01>.25f ? MfdCaution : MfdNominal);
			Paint->Text(FString::Printf(TEXT("%.0f M/S"),Tel.AirspeedMps),44.f,375.f,18.f,MfdActive,FP::Left,FP::Mono);
			Paint->Text(FString::Printf(TEXT("Q  %.1f KPA"),Tel.AirLoadKPa),478.f,375.f,18.f,MfdActive,FP::Right,FP::Mono);

			const auto Gauge = [&](float Y, const TCHAR* Name, float Level, const FLinearColor& Ink, const FString& Reading)
			{
				SpaceUi::Label(*Paint,Name,542.f,Y,16.f,MfdDim);
				Paint->Text(Reading,979.f,Y-4.f,22.f,Ink,FP::Right,FP::Mono);
				SpaceUi::Meter(*Paint,542.f,Y+28.f,436.f,11.f,Level,Ink,20);
			};
			const auto Percentage = [](float V) { return FString::Printf(TEXT("%.0f%%"),100.f*V); };
			Gauge(111.f,TEXT("CORE"),Tel.CoreHeat01,Core,FString::Printf(TEXT("%.0f K"),290.f+Tel.CoreHeat01*560.f));
			Gauge(171.f,TEXT("COOLER HEADROOM"),Tel.CoolerHeadroom01,Pump,Percentage(Tel.CoolerHeadroom01));
			Gauge(231.f,TEXT("LEADING EDGE"),Tel.SkinThermal01,Tel.EntrySheath01>.14f ? MfdCaution : MfdActive,Percentage(Tel.SkinThermal01));
			Gauge(291.f,TEXT("WEAPONS LOAD"),Tel.GunHeat01,MfdCaution,Percentage(Tel.GunHeat01));
			Gauge(351.f,TEXT("BOOST RESERVE"),Tel.BoostReserve01,Pump,Percentage(Tel.BoostReserve01));

			Paint->Text(FString::Printf(TEXT("BOOST LIMIT   %.0f%%"),Tel.BoostLimit01*100.f),
				41.f,551.f,20.f,Pump,FP::Left,FP::Mono);
			Paint->Text(FString::Printf(TEXT("RECHARGE   %.1f%%/S"),Tel.ReserveRateHz*100.f),
				980.f,551.f,20.f,Pump,FP::Right,FP::Mono);
			const TCHAR* Tip = !bReady ? TEXT("COOLING PUMP REQUIRES ENGINE POWER")
				: bRapid ? TEXT("COAST TO RECOVER BOOST FASTER   /   SELECT AUTO TO RESTORE FULL THRUST")
				: TEXT("SELECT RAPID TO TRADE PEAK BOOST FOR FASTER RECHARGE");
			Paint->Text(Tip,512.f,585.f,15.f,MfdDim,FP::Centre,FP::Mono);
		}

		const TCHAR* Mode=Tel.bWyvernFaceplate ? (bRapid ? TEXT("COOLING: RAPID") : TEXT("COOLING: AUTO"))
			: bRapid ? TEXT("COOLING    RAPID") : TEXT("COOLING    AUTO");
		AddMfdButton(Tel,Paint,OutButtons,TEXT("mfd_heat_rapid"),Mode,
			24.f,439.f,476.f,87.f,Pump,bReady,bRapid,HoveredId==TEXT("mfd_heat_rapid"),
			[Cmd,bRapid]() { if (Cmd.SetRapidCooling) { Cmd.SetRapidCooling(!bRapid); } });
		AddMfdButton(Tel,Paint,OutButtons,TEXT("mfd_heat_vent"),TEXT("EMERGENCY VENT"),
			522.f,439.f,478.f,87.f,MfdCaution,true,Tel.CoreHeat01>.75f,HoveredId==TEXT("mfd_heat_vent"),
			[Cmd]() { if (Cmd.EmergencyVentHeat) { Cmd.EmergencyVentHeat(); } });
	}

	void DrawHeatPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		if (Tel.bEntryMonitoring)
		{
			DrawWyvernHeat(Paint,Tel,Cmd,HoveredId,OutButtons);
			return;
		}
		const float CoreK = 290.f + Tel.CoreHeat01 * 560.f;
		if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 976.f, 326.f, Tel.CoreHeat01 > 0.75f ? MfdFault : MfdNominal);
			SpaceUi::Label(*Paint, TEXT("THERMAL & CRYO-COOLER TELEMETRY"), 44.f, 108.f, 14.f, MfdDim);
			Paint->Text(FString::Printf(TEXT("CORE TEMP: %.0f K  (%.0f%%)"), CoreK, Tel.CoreHeat01 * 100.f),
				44.f, 142.f, 28.f, Tel.CoreHeat01 > 0.75f ? MfdFault : MfdActive, FSpacePaint::Left, FSpacePaint::Bold);
			SpaceUi::Meter(*Paint, 44.f, 192.f, 920.f, 22.f, Tel.CoreHeat01, Tel.CoreHeat01 > 0.75f ? MfdFault : MfdCaution, 30);

			SpaceUi::Label(*Paint, FString::Printf(TEXT("COOLER DISSIPATION HEADROOM  %.0f%%"), Tel.CoolerHeadroom01 * 100.f),
				44.f, 242.f, 15.f, MfdNominal);
			SpaceUi::Meter(*Paint, 44.f, 268.f, 920.f, 18.f, Tel.CoolerHeadroom01, MfdNominal, 30);

			SpaceUi::Label(*Paint, FString::Printf(TEXT("WEAPONS THERMAL LOAD  %.0f%%"), Tel.GunHeat01 * 100.f),
				44.f, 316.f, 15.f, MfdCaution);
			SpaceUi::Meter(*Paint, 44.f, 342.f, 920.f, 18.f, Tel.GunHeat01, MfdCaution, 30);
		}

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_heat_vent"), TEXT("EMERGENCY CRYO-HEAT VENT"),
			24.f, 446.f, 976.f, 110.f, MfdCaution, true, Tel.CoreHeat01 > 0.75f,
			HoveredId == TEXT("mfd_heat_vent"),
			[Cmd]() { if (Cmd.EmergencyVentHeat) { Cmd.EmergencyVentHeat(); } });
	}

	// Use the same plan and metre stations as STS. The three larger rings
	// are contact shoes, the central square at the stern is the ramp lip.
	void DrawLandingSurvey(const FSpacePaint& Paint, const FSpaceMfdTelemetry& Tel)
	{
		using namespace spaceflight::field;
		const auto& SiteMap = Tel.Landing;
		const bool bNeutral = SiteMap.Message == Status::Clear || SiteMap.Message == Status::Down;
		const FLinearColor Ink = bNeutral ? MfdGreen : SiteMap.Blocked() ? MfdFault : MfdCaution;
		constexpr float X = 129.f, Y = 184.f, Span = 156.f;
		constexpr float Step = Span/24.f;
		Paint.Arc(X, Y, 83.f, MfdLine, 1.4f);
		Paint.Arc(X, Y, 49.f, MfdLine, 1.f);
		MfdPlan(Paint, Tel, X, Y, Span, MfdDim,EPlan::Survey);
		for (int I=0; I<Points; ++I)
		{
			const float U = X+static_cast<float>(Sounding[I].y)*Step;
			const float V = Y-static_cast<float>(Sounding[I].x-2.)*Step;
			const bool bDry = !(SiteMap.Wet & Survey::Bit(I));
			const FLinearColor Spot = !bDry ? MfdNominal : !SiteMap.Clear(I) ? MfdFault
				: (I < 3 && !Tel.bGearDown) ? MfdCaution : MfdGreen;
			const float Radius = I<3 || !SiteMap.Clear(I) ? 5.3f : 2.5f;
			Paint.Disc(U,V,Radius+1.3f,MfdBg);
			Paint.Disc(U,V,Radius,Spot);
			if (I<3)
			{
				Paint.Disc(U,V,2.9f,MfdBg);
				if (SiteMap.Message == Status::Down) { Paint.Disc(U,V,1.9f,Spot); }
			}
			else if (I==Ramp)
			{
				Paint.Frame(U-4.f,V-4.f,8.f,8.f,Spot,1.5f);
			}
		}
		const auto Row = [&](float Baseline, const TCHAR* Label, const FString& Value, bool bCaution)
		{
			SpaceUi::Label(Paint,Label,233.f,Baseline+3.f,14.f,MfdDim);
			Paint.Text(Value,449.f,Baseline,18.f,bCaution ? Ink : MfdActive,FP::Right,FP::Mono);
		};
		const bool bMark = Tel.bFineHover && Tel.TouchdownSec>=0.;
		if (bMark)
		{
			const FVector2D Start(X,Y+2.*Step);
			const FVector2D Mark = Start+FVector2D(Tel.HoverOffsetM.Y,-Tel.HoverOffsetM.X)*Step;
			if ((Mark-FVector2D(X,Y)).Size()<81.)
			{
				const FLinearColor Colour = SiteMap.Blocked() ? MfdCaution : MfdNominal;
				Paint.Line(Start.X,Start.Y,Mark.X,Mark.Y,Colour,1.5f);
				TouchdownMark(Paint,Mark,Colour,7.1f);
			}
		}
		const FString Title = bMark ? FString::Printf(TEXT("TOUCH IN   %.1f S"),Tel.TouchdownSec)
			: Tel.bFineHover ? TEXT("FIELD   /   HOVER") : TEXT("FIELD SURVEY");
		SpaceUi::Label(Paint,Title,233.f,104.f,14.f,MfdDim);
		Paint.Text(FieldCallout(SiteMap.Message),233.f,126.f,25.f,Ink,FP::Left,FP::Bold);
		Row(163.f, TEXT("SLOPE"),FString::Printf(TEXT("%.1f DEG"),SiteMap.SlopeDeg),SiteMap.Site==Status::Slope);
		Row(189.f, TEXT("RAMP"), FString::Printf(TEXT("%+.2f M"), SiteMap.ToeM),SiteMap.Site==Status::RampGap);
		Row(215.f, TEXT("DRIFT"),FString::Printf(TEXT("%.1f M/S"),SiteMap.DriftMps),SiteMap.Message==Status::Drift);
		Row(241.f, TEXT("SINK"), FString::Printf(TEXT("%.1f M/S"), FMath::Max(0.,SiteMap.SinkMps)),SiteMap.Message==Status::Sink);
		if (SiteMap.SlopeDeg>.3)
		{
			// The first arrow points uphill, the second along the drift.
			Caret(Paint,{322.,174.},8.f,static_cast<float>(FMath::RadiansToDegrees(SiteMap.UphillRad)),MfdActive);
		}
		if (SiteMap.DriftMps>.15)
		{
			const double Angle = FMath::Atan2(SiteMap.RightMps,SiteMap.ForwardMps);
			Caret(Paint,{322.,226.},8.f,static_cast<float>(FMath::RadiansToDegrees(Angle)),MfdActive);
		}
	}

	void DrawSelfStatusPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		// During motion the drive target and a fully-deployed limit switch
		// are different things. A second command reverses the existing one.
		const bool bWantGear = Tel.bEntryMonitoring ? Tel.bWantsGearDown : Tel.bGearDown;
		const bool bWantRamp = Tel.bEntryMonitoring ? Tel.bWantsRampOpen : Tel.bRampOpen;
		const bool bGearMoving = Tel.bEntryMonitoring && (bWantGear ? Tel.GearTravel01<.999f : Tel.GearTravel01>.001f);
		const bool bRampMoving = Tel.bEntryMonitoring && (bWantRamp ? Tel.RampTravel01<.999f : Tel.RampTravel01>.001f);
		const bool bRampHeld = Tel.bBoarding && (Tel.bRampOpen || bWantRamp);
		const bool bPanel=Tel.bWyvernFaceplate;
		if (bPanel && Paint && Paint->Canvas)
		{
			Panorama::Status(*Paint,Tel,bGearMoving,bRampMoving,bRampHeld);
		}
		else if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 446.f, 520.f, MfdNominal);
			if (Tel.Landing.Live) { DrawLandingSurvey(*Paint,Tel); }
			else
			{
				MfdFitLabel(*Paint, Tel.HullRegistry.IsEmpty() ? Tel.ShipName : Tel.HullRegistry,
					40.f, 102.f, 412.f, 26.f, 16.f, MfdDim, FSpacePaint::Left);
				MfdPlan(*Paint, Tel, 247.f, 202.f, 140.f, SpaceUi::Health(Tel.HullIntegrity01));
				if (Tel.bEntryMonitoring && Tel.AirMach>.095f)
				{
					Paint->Text(FString::Printf(TEXT("M  %.2f"),Tel.AirMach),42.f,201.f,16.f,
						Tel.AirMach>.93f && Tel.AirMach<1.07f ? MfdCaution : MfdNominal,FP::Left,FP::Mono);
				}
				Paint->Text(Tel.bOnGround ? TEXT("LANDED") : TEXT("IN FLIGHT"), 42.f, 149.f, 15.f, MfdDim, FSpacePaint::Left, FSpacePaint::Bold);
				Paint->Text(FString::Printf(TEXT("%.0f M/S"), Tel.SpeedMps), 42.f, 174.f, 19.f, MfdActive, FSpacePaint::Left, FSpacePaint::Mono);
				Paint->Text(TEXT("ASSIST"), 450.f, 149.f, 15.f, MfdDim, FSpacePaint::Right, FSpacePaint::Bold);
				Paint->Text(Tel.bCoupledFlight ? TEXT("ON") : TEXT("DRIFT"), 450.f, 174.f,
					19.f, Tel.bCoupledFlight ? MfdNominal : MfdCaution, FSpacePaint::Right, FSpacePaint::Mono);
				Paint->Text(bRampHeld ? TEXT("RAMP HELD") : bRampMoving ? TEXT("RAMP MOVING") :
					Tel.bRampOpen ? TEXT("RAMP OPEN") : TEXT("SEALED"),450.f,241.f,
					15.f,Tel.bRampOpen || bRampMoving ? MfdCaution : MfdGreen,FP::Right,FP::Bold);
			}
			SpaceUi::Label(*Paint, FString::Printf(TEXT("HULL INTEGRITY  %.0f%%"), Tel.HullIntegrity01 * 100.f), 40.f, 292.f, 15.f, SpaceUi::Health(Tel.HullIntegrity01));
			SpaceUi::Meter(*Paint, 40.f, 318.f, 412.f, 16.f, Tel.HullIntegrity01, SpaceUi::Health(Tel.HullIntegrity01), 20);

			float BayY = 354.f;
			const int32 MaxShow = FMath::Min(Tel.BayHealth.Num(), 6);
			for (int32 i = 0; i < MaxShow; ++i)
			{
				const auto& Bay = Tel.BayHealth[i];
				MfdFitLabel(*Paint, Bay.Key.ToUpper(), 40.f, BayY-4.f, 145.f, 23.f, 16.f, MfdDim, FSpacePaint::Left);
				SpaceUi::Meter(*Paint, 198.f, BayY+2.f, 187.f, 12.f, Bay.Value, SpaceUi::Health(Bay.Value), 12);
				Paint->Text(FString::Printf(TEXT("%.0f%%"), 100.f*Bay.Value), 450.f, BayY-3.f, 17.f,
					SpaceUi::Health(Bay.Value), FSpacePaint::Right, FSpacePaint::Mono);
				BayY += 38.f;
			}
			MfdTray(*Paint, 492.f, 92.f, 508.f, 520.f, MfdNominal);
			SpaceUi::Label(*Paint, Tel.bCanopyFitted ? TEXT("ACTUATORS AND CANOPY") : TEXT("DOORS, GEAR AND LIGHTS"),
				510.f, 108.f, 16.f, MfdDim);
		}

		// Row 1: Gear & Ramp
		const float GearX=bPanel ? 34.f : 512.f;
		const float RampX=bPanel ? 264.f : 754.f;
		const float GearY=bPanel ? 336.f : 144.f;
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_gear"),
			bGearMoving ? (bWantGear ? TEXT("GEAR: EXTENDING") : TEXT("GEAR: RETRACTING"))
				: Tel.bGearDown ? TEXT("GEAR: DEPLOYED") : TEXT("GEAR: RETRACTED"),
			GearX,GearY,224.f,74.f,bGearMoving ? MfdCaution : Tel.bGearDown ? MfdGreen : MfdNominal,true,bWantGear,
			HoveredId == TEXT("mfd_sts_gear"),
			[Cmd,bWantGear]() { if (Cmd.SetGear) { Cmd.SetGear(!bWantGear); } });

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_ramp"),
			bRampHeld ? TEXT("RAMP: HELD") : bRampMoving ? (bWantRamp ? TEXT("RAMP: LOWERING") : TEXT("RAMP: RAISING"))
				: Tel.bRampOpen ? TEXT("RAMP: OPEN") : TEXT("RAMP: SEALED"),
			RampX,GearY,224.f,74.f,Tel.bRampOpen || bRampMoving ? MfdCaution : MfdNominal,!bRampHeld,bWantRamp,
			HoveredId == TEXT("mfd_sts_ramp"),
			[Cmd,bWantRamp]() { if (Cmd.SetRamp) { Cmd.SetRamp(!bWantRamp); } });
		if (Paint && Paint->Canvas)
		{
			if (bGearMoving) { Paint->Rect(GearX+12,GearY+67,200.f*Tel.GearTravel01,4.f,MfdCaution); }
			if (bRampMoving) { Paint->Rect(RampX+12,GearY+67,200.f*Tel.RampTravel01,4.f,MfdCaution); }
		}

		// Row 2: Door Locks & Cabin Lights (cycles Off -> Normal -> Tactical Red)
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_doors"),
			Tel.bDoorsLocked ? TEXT("DOORS: LOCKED") : TEXT("DOORS: UNLOCKED"),
			GearX,bPanel ? 430.f : 236.f,bPanel ? 454.f : 224.f,74.f,
			Tel.bDoorsLocked ? MfdFault : MfdNominal, !Tel.bBoarding || Tel.bDoorsLocked, Tel.bDoorsLocked,
			HoveredId == TEXT("mfd_sts_doors"),
			[Cmd, Cur = Tel.bDoorsLocked]() { if (Cmd.SetDoorsLocked) { Cmd.SetDoorsLocked(!Cur); } });

		const FString CabinLbl = Tel.CabinLightMode == 0
			? TEXT("CABIN: OFF")
			: (Tel.CabinLightMode == 2 ? TEXT("CABIN: RED ALERT") : TEXT("CABIN: NORMAL"));
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_light_cabin"), CabinLbl,
			bPanel ? 34.f : 754.f, bPanel ? 524.f : 236.f, bPanel ? 454.f : 224.f, 74.f,
			Tel.CabinLightMode == 2 ? MfdFault : (Tel.CabinLightMode == 1 ? MfdNominal : MfdOffline),
			true, Tel.CabinLightMode > 0, HoveredId == TEXT("mfd_sts_light_cabin"),
			[Cmd, NextMode = (Tel.CabinLightMode + 1) % 3]()
			{
				if (Cmd.SetLightChannel) { Cmd.SetLightChannel(ESpaceShipLightChannel::Cabin, NextMode); }
			});

		// Row 3: Nav Strobes & Landing Gear Floods
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_light_nav"),
			Tel.bNavLightsOn ? TEXT("NAV STROBES: ON") : TEXT("NAV STROBES: OFF"),
			512.f, bPanel ? 430.f : 328.f, 224.f, 74.f, Tel.bNavLightsOn ? MfdNominal : MfdOffline, true, Tel.bNavLightsOn,
			HoveredId == TEXT("mfd_sts_light_nav"),
			[Cmd, Cur = Tel.bNavLightsOn]()
			{
				if (Cmd.SetLightChannel) { Cmd.SetLightChannel(ESpaceShipLightChannel::NavStrobes, Cur ? 0 : 1); }
			});

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_light_flood"),
			Tel.bGearFloodsOn ? TEXT("GEAR FLOODS: ON") : TEXT("GEAR FLOODS: OFF"),
			754.f, bPanel ? 430.f : 328.f, 224.f, 74.f, Tel.bGearFloodsOn ? MfdCaution : MfdOffline, true, Tel.bGearFloodsOn,
			HoveredId == TEXT("mfd_sts_light_flood"),
			[Cmd, Cur = Tel.bGearFloodsOn]()
			{
				if (Cmd.SetLightChannel) { Cmd.SetLightChannel(ESpaceShipLightChannel::GearFloods, Cur ? 0 : 1); }
			});

		// Row 4: Full-width Forward High-Power Searchlight Beam (180,000 cd)
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_sts_light_beam"),
			bPanel ? (Tel.bForwardBeamOn ? TEXT("SEARCHLIGHT: ON") : TEXT("SEARCHLIGHT: OFF"))
				: Tel.bForwardBeamOn ? TEXT("FORWARD SEARCHLIGHT BEAM (180K CD): ON") : TEXT("FORWARD SEARCHLIGHT BEAM: OFF"),
			512.f,bPanel ? 336.f : 424.f,466.f,bPanel ? 74.f : 84.f,Tel.bForwardBeamOn ? MfdActive : MfdNominal,true,Tel.bForwardBeamOn,
			HoveredId == TEXT("mfd_sts_light_beam"),
			[Cmd, Cur = Tel.bForwardBeamOn]()
			{
				if (Cmd.SetLightChannel) { Cmd.SetLightChannel(ESpaceShipLightChannel::ForwardBeam, Cur ? 0 : 1); }
			});

		if (Tel.bCanopyFitted)
		{
			const bool bIce = Tel.CanopyFrost>.13f;
			const bool bWet = Tel.CanopyWater>.11f;
			AddMfdButton(Tel,Paint,OutButtons,TEXT("mfd_sts_glass"),
				Tel.bCanopyHeater ? TEXT("GLASS HEAT: ON") : TEXT("GLASS HEAT: OFF"),
				512.f,524.f,224.f,72.f,Tel.bCanopyHeater ? MfdGreen : bIce ? MfdCaution : MfdNominal,
				Tel.bPowerPlantOnline,Tel.bCanopyHeater,HoveredId==TEXT("mfd_sts_glass"),
				[Cmd, Cur=Tel.bCanopyHeater]() { if (Cmd.SetCanopyHeater) { Cmd.SetCanopyHeater(!Cur); } });
			if (Paint && Paint->Canvas)
			{
				const bool bWarm = Tel.CanopyHeat>.04f || Tel.bCanopyHeater;
				const float Level = bWarm ? Tel.CanopyHeat : bIce ? Tel.CanopyFrost : Tel.CanopyWater;
				const TCHAR* Reading = bWarm ? (Tel.bCanopyHeater ? TEXT("HEAT") : TEXT("COOLING"))
					: bIce ? TEXT("FROST") : bWet ? TEXT("WATER") : TEXT("CLEAR");
				const auto Tint = bWarm || (bIce && !Tel.bCanopyHeater) ? MfdCaution : bWet ? MfdActive : MfdGreen;
				MfdFitLabel(*Paint,Reading,758.f,531.f,132.f,26.f,18.f,Tint,FSpacePaint::Left);
				if (bWarm || bIce || bWet)
				{
					Paint->Text(FString::Printf(TEXT("%.0f%%"),100.f*Level),976.f,535.f,18.f,Tint,
						FSpacePaint::Right,FSpacePaint::Mono);
				}
				SpaceUi::Meter(*Paint,758.f,570.f,218.f,12.f,Level,Tint,12);
			}
		}
	}

	void DrawTargetPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 976.f, 290.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("LOCAL CONTACTS   /   TRANSPONDER"), 44.f, 108.f, 14.f, MfdDim);
			Paint->Text(Tel.TargetName.ToUpper(), 44.f, 142.f, 30.f, MfdActive, FSpacePaint::Left, FSpacePaint::Bold);
			const FString Track = Tel.bRadioContact
				? FString::Printf(TEXT("RANGE   %.0f M     /     CLOSURE   %+.0f M/S     /     %s"), Tel.TargetDistM, Tel.ClosingMps, *Tel.ContactCourse)
				: FString(TEXT("SELECT A NEARBY SHIP TO CALL"));
			Paint->Text(Track,
				44.f, 188.f, 17.f, MfdCaution, FSpacePaint::Left, FSpacePaint::Bold);
			if (Tel.bIdentified)
			{
				SpaceUi::Label(*Paint, FString::Printf(TEXT("SHIELDS  %.0f%%"), Tel.TargetShield01 * 100.f), 44.f, 232.f, 14.f, MfdNominal);
				SpaceUi::Meter(*Paint, 44.f, 256.f, 920.f, 16.f, Tel.TargetShield01, MfdNominal, 24);
				SpaceUi::Label(*Paint, FString::Printf(TEXT("HULL  %.0f%%"), Tel.TargetHull01 * 100.f), 44.f, 296.f, 14.f, SpaceUi::Health(Tel.TargetHull01));
				SpaceUi::Meter(*Paint, 44.f, 320.f, 920.f, 16.f, Tel.TargetHull01, SpaceUi::Health(Tel.TargetHull01), 24);
			}
			else
			{
				SpaceUi::Label(*Paint, Tel.bRadioContact ? TEXT("SCAN TO READ SHIP STATUS") : TEXT("LOCAL RANGE   30 KM"),
					44.f, 280.f, 18.f, MfdNominal);
			}
		}

		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_tgt_sub"), TEXT("NEXT CONTACT"),
			24.f, 412.f, 310.f, 96.f, MfdCaution, true, false, HoveredId == TEXT("mfd_tgt_sub"),
			[Cmd]() { if (Cmd.CycleContact) { Cmd.CycleContact(); } else if (Cmd.CycleSubTarget) { Cmd.CycleSubTarget(); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_tgt_scan"), TEXT("SCAN CONTACT"),
			356.f, 412.f, 312.f, 96.f, MfdNominal, Tel.bRadioContact, Tel.bIdentified, HoveredId == TEXT("mfd_tgt_scan"),
			[Cmd]() { if (Cmd.ScanTarget) { Cmd.ScanTarget(); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_tgt_hail"), TEXT("HAIL CONTACT"),
			690.f, 412.f, 310.f, 96.f, MfdGreen, Tel.bRadioContact && Tel.bAtHelm, false, HoveredId == TEXT("mfd_tgt_hail"),
			[Cmd]() { if (Cmd.HailTarget) { Cmd.HailTarget(); } });
	}

	void DrawCommsPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		const bool bAssigned = Tel.SlotSeconds > 0.f || Tel.bAutoLanding;
		if (Paint && Paint->Canvas)
		{
			const FString Status = Tel.bBoarding ? FString(TEXT("WAIT FOR THE AISLE TO CLEAR"))
				: Tel.bAutoLanding ? FString(TEXT("FLIGHT COMPUTER HAS CONTROL"))
				: bAssigned ? FString::Printf(TEXT("BERTH HELD   %.0f S"), Tel.SlotSeconds)
				: Tel.bDeparture ? FString(TEXT("SPACE   LIFT OFF")) : !Tel.bAtHelm ? FString(TEXT("PILOT REQUIRED")) : FString();
			if (Tel.bWyvernFaceplate)
			{
				Panorama::Channel(*Paint,Tel,Status,bAssigned);
			}
			else
			{
				MfdTray(*Paint, 24.f, 92.f, 976.f, 240.f, MfdNominal);
				SpaceUi::Label(*Paint, TEXT("FLIGHT CONTROL   /   LOCAL CHANNEL"), 44.f, 108.f, 14.f, MfdDim);
				Paint->Text(Tel.CommsChannel.ToUpper(), 44.f, 137.f, 26.f, MfdActive, FSpacePaint::Left, FSpacePaint::Bold);
				const FString Pad = Tel.AssignedPad + TEXT("   /   ") + Tel.LandingStage;
				Paint->Text(Pad, 44.f, 182.f, 22.f, Tel.bBoarding ? MfdCaution : bAssigned || Tel.bOnGround ? MfdGreen : MfdNominal, FSpacePaint::Left, FSpacePaint::Bold);
				if (Tel.bHasBerth)
				{
					const FString Course = FString::Printf(TEXT("HEIGHT   %.1f M     OFFSET   %.1f M     SINK   %.1f M/S"),
						FMath::Max(Tel.PadOffsetM.Z, 0.), Tel.PadOffsetM.Size2D(), Tel.SinkMps);
					Paint->Text(Course, 44.f, 228.f, 17.f, MfdNominal, FSpacePaint::Left, FSpacePaint::Mono);
					PadScope(*Paint, FVector2D(865., 212.), 92.f, Tel.PadSizeM, Tel.PadOffsetM, Tel.PadYawDeg, bAssigned ? MfdGreen : MfdNominal);
				}
				SpaceUi::Label(*Paint, Status, 44.f, 279.f, 15.f, MfdCaution);
			}
		}

		const TCHAR* Request = Tel.bAutoLanding ? TEXT("TAKE CONTROL") : bAssigned ? TEXT("ENGAGE AUTOLAND") : TEXT("REQUEST LANDING PAD");
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_com_land"), Request,
			24.f, 360.f, 474.f, 104.f, MfdGreen, !Tel.bOnGround && Tel.bHasBerth && Tel.bAtHelm, bAssigned, HoveredId == TEXT("mfd_com_land"),
			[Cmd]() { if (Cmd.RequestLandingPad) { Cmd.RequestLandingPad(); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_com_takeoff"), Tel.bBoarding ? TEXT("DEPARTURE HELD") : bAssigned ? TEXT("RELEASE BERTH") : TEXT("PREPARE DEPARTURE"),
			526.f, 360.f, 474.f, 104.f, MfdNominal, Tel.bAtHelm && !Tel.bBoarding && (Tel.bOnGround || bAssigned), Tel.bDeparture, HoveredId == TEXT("mfd_com_takeoff"),
			[Cmd]() { if (Cmd.RequestTakeoff) { Cmd.RequestTakeoff(); } });
		const FString Hail = Tel.bRadioContact ? TEXT("HAIL   /   ") + Tel.TargetName : FString(TEXT("SELECT A CONTACT ON TGT"));
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_com_hail"), Hail,
			24.f, 488.f, 976.f, 84.f, MfdCaution, Tel.bAtHelm && Tel.bRadioContact, false, HoveredId == TEXT("mfd_com_hail"),
			[Cmd]() { if (Cmd.HailTarget) { Cmd.HailTarget(); } });
	}

	// Five seconds along the projected path, left to right. Both curves
	// share a vertical scale, even on a world below the sea-level datum.
	void DrawGroundProfile(const FP& Paint, const FSpaceMfdTelemetry& Tel)
	{
		const auto& Points = Tel.TerrainProfileM;
		const int32 N = Points.Num()-1;
		if (N<1) { return; }
		constexpr float Left = 511.f, Right = 978.f, Top = 163.f, Bottom = 321.f;
		const bool bCross = Tel.TerrainWarningSec>=0.f;
		const FLinearColor Accent = !bCross ? MfdGreen : Tel.bTerrainCritical ? MfdFault : MfdCaution;
		const FString Readout = bCross ? FString::Printf(TEXT("TERRAIN  %.1f S"),Tel.TerrainWarningSec)
			: FString::Printf(TEXT("LOW  %.0f M"),FMath::Max(0.f,Tel.TerrainMarginM));
		Paint.Rect(Left-21.f,114.f,2.f,234.f,MfdLine);
		SpaceUi::Label(Paint,TEXT("TERRAIN    /    +5 S"),Left,114.f,14.f,MfdNominal);
		Paint.Text(Readout,Right,111.f,20.f,Accent,FP::Right,FP::Bold);
		double Low=-6., High=9.;
		for (const auto& P : Points)
		{
			Low=FMath::Min3(Low,P.X,P.Y);
			High=FMath::Max3(High,P.X,P.Y);
		}
		const auto Pos = [&](int32 Index,double M)
		{
			return FVector2D(Left+(Right-Left)*Index/N, Top+(Bottom-Top)*(High-M)/(High-Low));
		};
		Paint.Rect(Left,Top-11.f,Right-Left,Bottom-Top+22.f,MfdBg);
		for (int32 I=0; I<=5; ++I)
		{
			const float X=Left+(Right-Left)*I/5.f;
			Paint.Line(X,Top-8.f,X,Bottom+12.f,MfdLine,1.f);
			Paint.Text(I==0 ? FString(TEXT("NOW")) : FString::Printf(TEXT("+%d"),I),
				X,Bottom+16.f,15.f,MfdDim,I==0 ? FP::Left : I==5 ? FP::Right : FP::Centre,FP::Mono);
		}
		const float Level = static_cast<float>(Pos(0,0.).Y);
		Paint.Line(Left,Level,Right,Level,MfdLine,1.5f);
		for (int32 I=1; I<=N; ++I)
		{
			const auto A=Pos(I-1,Points[I-1].Y), B=Pos(I,Points[I].Y);
			const FVector2D C(B.X,Bottom+11.f), D(A.X,Bottom+11.f);
			const FLinearColor Colour = bCross && I*5.f/N>=Tel.TerrainWarningSec ? Accent : MfdDim;
			const auto Crest=MfdTint(Colour,.57f);
			const auto Base=MfdTint(Colour,.16f);
			Paint.Triangle(A,B,C,Crest,Crest,Base);
			Paint.Triangle(A,C,D,Crest,Base,Base);
			Paint.Line(A,B,Colour,2.f);
		}
		for (int32 I=1; I<=N; ++I)
		{
			const auto A=Pos(I-1,Points[I-1].X), B=Pos(I,Points[I].X);
			Paint.Line(A,B,MfdBg,7.f);
			Paint.Line(A,B,MfdNominal,3.2f);
		}
		Paint.Triangle({Left-6.f,Level-8.f},{Left+14.f,Level},{Left-6.f,Level+8.f},MfdActive);
		if (bCross)
		{
			const float X = Left + (Right-Left)*Tel.TerrainWarningSec/5.f;
			Paint.Line(X,Top-11.f,X,Bottom+11.f,Accent,2.75f);
			Paint.Triangle({X-7.f,Top-12.f},{X+7.f,Top-12.f},{X,Top},Accent);
		}
	}

	// A route overview belongs to NAV, with a live closing target on the
	// left and the true plan view on the right. A terrain alert can take
	// the entire right side without hiding controls, speed or climb.
	void DrawCourseOverview(const FSpacePaint& Paint, const FSpaceMfdTelemetry& Tel, const FSpaceCourseChart& Chart)
	{
		using namespace spaceflight::course;
		const bool bEnd = Chart.Gate>Legs;
		const auto& Cue = Chart.Corner;
		const bool bCoached = Chart.Assistance==Guidance::Coach;
		const bool bBrake = bCoached && Cue.Call==Advice::Brake;
		const bool bEase = bCoached && Cue.Call==Advice::Ease;
		const bool bPersonal = Chart.Trace==spaceflight::course::Trace::Personal;
		const FLinearColor TraceInk = bPersonal ? MfdGreen : MfdCaution;
		const FLinearColor CueInk = bBrake ? MfdFault : bEase ? MfdCaution : MfdActive;
		const FString Stage = bEnd ? FString(TEXT("FINISH")) : Chart.Gate==0 ? FString(TEXT("START")) :
			FString::Printf(TEXT("GATE %02d / %02d"),Chart.Gate,Legs);
		MfdTray(Paint,24.f,92.f,976.f,288.f,MfdNominal);
		MfdFitLabel(Paint,Chart.bOrbit ? TEXT("ORBITAL CIRCUIT") : TEXT("LOCAL CIRCUIT"),44.f,106.f,222.f,31.f,18.f,MfdNominal,FP::Left);
		MfdFitLabel(Paint,Stage,271.f,106.f,196.f,31.f,19.f,MfdActive,FP::Right);
		const TCHAR* Call = Cue.Call==Advice::Rejoin ? TEXT("REJOIN") : bBrake ? TEXT("BRAKE") : bEase ? TEXT("EASE") : TEXT("TARGET");
		const FString Order = bEnd ? FString::Printf(TEXT("LAP     %.2f S"),Chart.Score)
			: Cue.Call==Advice::Rejoin ? FString(TEXT("TURN TO REJOIN"))
			: FString::Printf(TEXT("%s     %.0f M/S"),Call,Cue.TargetMps);
		MfdFitLabel(Paint,Order,44.f,145.f,422.f,46.f,31.f,CueInk,FP::Left);
		const FString Delta = Chart.Gate>1
			? FString::Printf(TEXT("%s   %+.2f S"),bPersonal ? TEXT("BEST") : TEXT("PACE"),Chart.Split)
			: FString::Printf(TEXT("SPD   %.0f M/S"),Tel.SpeedMps);
		MfdFitLabel(Paint,Delta,44.f,207.f,206.f,34.f,20.f,TraceInk,FP::Left);
		if (!bEnd)
		{
			MfdFitLabel(Paint,FString::Printf(TEXT("%s   %.0f M"),Chart.ClimbM>=0. ? TEXT("UP") : TEXT("DOWN"),
				FMath::Abs(Chart.ClimbM)),260.f,207.f,208.f,34.f,20.f,MfdNominal,FP::Right);
		}
		if (Tel.TerrainProfileM.Num()>1 && (Tel.bTerrainCritical || Tel.TerrainWarningSec>=0.f))
		{
			DrawGroundProfile(Paint,Tel);
			return;
		}
		constexpr int32 Steps=FSpaceCourseChart::Steps;
		constexpr int32 Samples=Legs*Steps;
		FVector2D Lo=Chart.Track[0],Hi=Lo;
		for (const auto& Point : Chart.Track)
		{
			Lo.X = FMath::Min(Lo.X,Point.X);
			Lo.Y = FMath::Min(Lo.Y,Point.Y);
			Hi.X = FMath::Max(Hi.X,Point.X);
			Hi.Y = FMath::Max(Hi.Y,Point.Y);
		}
		const FVector2D Centre(748.,235.);
		const double Scale = FMath::Min(417./FMath::Max(1.,Hi.X-Lo.X),199./FMath::Max(1.,Hi.Y-Lo.Y));
		const auto Map = [=](const FVector2D& P)
		{
			const auto Q = Centre+(P-(Lo+Hi)*.5)*Scale;
			return FVector2D(FMath::Clamp(Q.X,523.,974.),FMath::Clamp(Q.Y,122.,350.));
		};
		Paint.Rect(491.f,112.f,1.5f,244.f,MfdLine);
		for (int32 I=0; I<Samples; ++I)
		{
			const int32 Leg = I/Steps;
			const bool bActive = Leg+1==Chart.Gate;
			const auto Score = Chart.Scores[Leg];
			const auto Ink = bActive ? CueInk : Score==Event::Matched ? MfdNominal :
				Score==Event::Missed ? MfdCaution : Score==Event::Cleared ? MfdActive : MfdDim;
			Paint.Line(Map(Chart.Track[I]),Map(Chart.Track[(I+1)%Samples]),Ink,bActive ? 6.f : 3.1f);
		}
		for (int32 I=0; I<Legs; ++I)
		{
			const auto Point = Map(Chart.Track[I*Steps]);
			const bool bActive = !bEnd && I==Chart.Gate%Legs;
			const float Half = bActive ? 9.f : 5.f;
			Paint.Rect(Point.X-Half,Point.Y-Half,2.f*Half,2.f*Half,I==0 ? MfdCaution : bActive ? CueInk : MfdNominal);
			Paint.Rect(Point.X-Half+2.f,Point.Y-Half+2.f,2.f*Half-4.f,2.f*Half-4.f,MfdBg);
		}
		if (Chart.bReference)
		{
			const auto P = Map(Chart.Reference);
			Paint.Frame(P.X-7.f,P.Y-7.f,14.f,14.f,TraceInk,4.f);
		}
		const auto P = Map(Chart.Aircraft);
		const auto Along = Chart.Heading.IsNearlyZero() ? FVector2D(1.,0.) : Chart.Heading;
		const FVector2D Right(-Along.Y,Along.X);
		Paint.Triangle(P+Along*21.,P-Along*11.+Right*14.,P-Along*11.-Right*14.,MfdBg);
		Paint.Triangle(P+Along*15.,P-Along*8.+Right*9.,P-Along*8.-Right*9.,MfdActive);
	}

	// Navigation remains manual. The coloured ring is where the hull
	// would come to rest with centred controls and the brake held.
	void DrawReturnOverview(const FP& Paint,const FSpaceMfdTelemetry& Tel,const FSpaceReturnChart& Chart)
	{
		using spaceflight::arrival::Advice;
		const auto& G = Chart.Guidance;
		const bool bWarn = Chart.Urgent();
		const FLinearColor Ink = bWarn ? MfdCaution : MfdGreen;
		const auto Range = [](double M){ return SpaceInstruments::Metres(FMath::Abs(M)).ToUpper(); };
		MfdTray(Paint,24.f,92.f,976.f,288.f,Ink);
		SpaceUi::Label(Paint,TEXT("RETURN    /    MANUAL"),44.f,110.f,14.f,MfdNominal);
		MfdFitLabel(Paint,Range(G.RangeM),279.f,105.f,187.f,27.f,19.f,MfdActive,FP::Right);
		MfdFitLabel(Paint,Chart.Destination,44.f,139.f,422.f,34.f,24.f,MfdActive,FP::Left);
		MfdFitLabel(Paint,Chart.Instruction(),44.f,177.f,422.f,48.f,32.f,Ink,FP::Left);
		Paint.Rect(44.f,230.f,422.f,1.f,MfdLine);
		const auto Row = [&Paint](float Y,const TCHAR* Title,const FString& Value,const FLinearColor& Tint)
		{
			SpaceUi::Label(Paint,Title,44.f,Y+6.f,14.f,MfdDim);
			Paint.Text(Value,466.f,Y,21.f,Tint,FP::Right,FP::Mono);
		};
		const bool bSuspended = G.Mode==Advice::LeaveCruise || G.Mode==Advice::Engines || !G.Valid();
		const bool bHover = G.Near && G.Mode!=Advice::GoAround && G.Mode!=Advice::Climb;
		if (bSuspended) { return; }
		Row(242.f,TEXT("SPEED   /   AIM"),FString::Printf(TEXT("%.0f  /  %.0f M/S"),Chart.SpeedMps,G.TargetMps),MfdActive);
		if (bHover || G.Vertical)
		{
			Row(284.f,TEXT("HEIGHT   /   AIM"),FString::Printf(TEXT("%.0f  /  %.0f M"),G.HeightM,G.HoverM),MfdActive);
		}
		else
		{
			Row(284.f,TEXT("PITCH   /   TURN"),FString::Printf(TEXT("%+.0f    %s %.0f"),FMath::RadiansToDegrees(G.PitchRad),
				G.HeadingRad<0. ? TEXT("L") : TEXT("R"),FMath::Abs(FMath::RadiansToDegrees(G.HeadingRad))),MfdActive);
		}
		Row(326.f,TEXT("BRAKE TRAVEL"),G.CanStop ? Range(G.StopM) : TEXT("> ")+Range(G.StopM),bWarn ? Ink : MfdNominal);
		if (Tel.TerrainProfileM.Num()>1 && (!bHover || Tel.bTerrainCritical))
		{
			DrawGroundProfile(Paint,Tel);
			return;
		}
		Paint.Rect(490.f,114.f,2.f,234.f,MfdLine);
		if (bHover || G.Vertical || G.Mode==Advice::Turn || G.Mode==Advice::GoAround)
		{
			const auto Centre = FVector2D(636.,237.);
			const double Scale = FMath::Max3(15.,G.ArcM,Chart.StopM.Size())*1.13;
			const auto Plot = [Centre,Scale](const FVector2D& AheadM)
			{
				return Centre+FVector2D(AheadM.Y,-AheadM.X)*(106./Scale);
			};
			const auto Stop = Plot(Chart.StopM);
			const auto Goal = Plot(Chart.AlongM);
			Paint.Arc(Centre.X,Centre.Y,106.f,MfdLine,2.f);
			Paint.Arc(Centre.X,Centre.Y,53.f,MfdLine,1.f);
			Paint.Line(Centre-FVector2D(0.,106.),Centre+FVector2D(0.,106.),MfdLine,1.f);
			Paint.Line(Centre-FVector2D(106.,0.),Centre+FVector2D(106.,0.),MfdLine,1.f);
			Paint.Line(Centre,Goal,MfdGreen,1.5f);
			if (G.CanStop && Chart.StopM.Size()>.2)
			{
				Paint.Line(Centre,Stop,MfdCaution,2.f);
				Paint.Arc(Stop.X,Stop.Y,7.f,MfdCaution,2.f);
			}
			Diamond(Paint,Goal,10.f,MfdGreen,2.5f);
			Caret(Paint,Centre,8.f,0.f,MfdActive);
			SpaceUi::Label(Paint,TEXT("HEADING UP"),766.f,119.f,14.f,MfdDim);
			MfdFitLabel(Paint,Range(Scale),766.f,143.f,200.f,30.f,20.f,MfdNominal,FP::Left);
			const auto Label = [&Paint,&Range](float Y,double M,const TCHAR* Neg,const TCHAR* Pos)
			{
				SpaceUi::Label(Paint,M<0. ? Neg : Pos,766.f,Y+4.f,14.f,MfdDim);
				MfdFitLabel(Paint,Range(M),850.f,Y,124.f,26.f,19.f,MfdActive,FP::Right);
			};
			Label(191.f,Chart.AlongM.X,TEXT("AFT"),TEXT("FWD"));
			Label(231.f,Chart.AlongM.Y,TEXT("LEFT"),TEXT("RIGHT"));
			Label(271.f,G.HoverM-G.HeightM,TEXT("DOWN"),TEXT("UP"));
			SpaceUi::Label(Paint,TEXT("STOP IF BRAKED"),797.f,327.f,13.f,MfdCaution);
			Paint.Arc(775.f,334.f,7.f,MfdCaution,2.f);
			return;
		}
		// Radial elevation along the great circle. This is the chosen
		// approach slope, independent of the rolling horizon in the HUD.
		SpaceUi::Label(Paint,TEXT("GLIDE  /  PROFILE"),511.f,113.f,14.f,MfdNominal);
		MfdFitLabel(Paint,FString::Printf(TEXT("%+.0f M/S"),G.ClimbMps),776.f,105.f,202.f,31.f,20.f,MfdActive,FP::Right);
		const double Low = FMath::Min(G.HoverM,G.HeightM);
		const double High = FMath::Max3(G.HoverM+500.,G.HeightM,G.PathM);
		const auto At = [Low,High](double X,double Height)
		{
			return FVector2D(536.+X*408.,308.-FMath::Clamp((Height-Low)/(High-Low),-.09,1.09)*135.);
		};
		Paint.Rect(511.f,151.f,467.f,174.f,MfdBg);
		for (int32 I=0; I<5; ++I)
		{
			const double Frac = I*.25;
			Paint.Line(At(Frac,Low),At(Frac,High),MfdLine,1.f);
			const double H = Low+(High-Low)*Frac;
			Paint.Line(At(0.,H),At(1.,H),MfdLine,1.f);
		}
		const FVector2D Here = At(0.,G.HeightM);
		const FVector2D Goal = At(1.,G.HoverM);
		Paint.Line(At(0.,G.PathM),Goal,MfdGreen,2.5f);
		Diamond(Paint,Goal,8.f,MfdGreen);
		Paint.Disc(Here.X,Here.Y,5.5f,MfdActive);
		if (G.CanStop)
		{
			const double Forward = FVector2D::DotProduct(Chart.StopM,Chart.AlongM.GetSafeNormal());
			const FVector2D End = At(FMath::Clamp(Forward/FMath::Max(1.,G.ArcM),0.,1.),G.HeightM-Chart.FallM);
			Paint.Line(Here,End,MfdCaution,2.f);
			Paint.Arc(End.X,End.Y,8.f,MfdCaution,2.f);
		}
		SpaceUi::Label(Paint,TEXT("STOP IF BRAKED"),540.f,339.f,13.f,MfdCaution);
		Paint.Arc(520.f,346.f,7.f,MfdCaution,2.f);
		MfdFitLabel(Paint,FString::Printf(TEXT("HOVER   %.0f M"),G.HoverM),779.f,329.f,195.f,31.f,16.f,MfdGreen,FP::Right);
	}


	void DrawNavPage(
		const FSpacePaint* Paint,
		const FSpaceMfdTelemetry& Tel,
		const FSpaceMfdCommands& Cmd,
		const FString& HoveredId,
		TArray<FSpaceScreenButton>& OutButtons)
	{
		if (Tel.CourseChart)
		{
			using spaceflight::course::Guidance;
			const auto& Chart = *Tel.CourseChart;
			if (Paint && Paint->Canvas) { DrawCourseOverview(*Paint,Tel,Chart); }
			const bool bBest = Chart.Trace==spaceflight::course::Trace::Personal;
			const bool bShow = Chart.Trace!=spaceflight::course::Trace::Off;
			const TCHAR* TraceName = !bShow ? TEXT("OFF") : bBest ? TEXT("BEST") : TEXT("PACE");
			const TCHAR* Assistance = Chart.Assistance==Guidance::Coach ? TEXT("COACH") :
				Chart.Assistance==Guidance::Line ? TEXT("LINE") : TEXT("GATES");
			AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_trace"), FString(TEXT("TRACE: "))+TraceName,
				44.f,264.f,202.f,94.f,bBest ? MfdGreen : MfdCaution,Tel.bAtHelm,bShow,HoveredId==TEXT("mfd_nav_trace"),
				[Cmd]() { if (Cmd.CycleCourseGuide) { Cmd.CycleCourseGuide(true); } });
			AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_aid"), FString(TEXT("AID: "))+Assistance,
				264.f,264.f,202.f,94.f,MfdNominal,Tel.bAtHelm,true,HoveredId==TEXT("mfd_nav_aid"),
				[Cmd]() { if (Cmd.CycleCourseGuide) { Cmd.CycleCourseGuide(false); } });
		}
		else if (Tel.ReturnChart)
		{
			if (Paint && Paint->Canvas) { DrawReturnOverview(*Paint,Tel,*Tel.ReturnChart); }
		}
		else if (Paint && Paint->Canvas && Tel.bWyvernFaceplate)
		{
			const bool bProfile=Tel.TerrainProfileM.Num()>1;
			Panorama::Navigation(*Paint,Tel,bProfile);
			if (bProfile) { DrawGroundProfile(*Paint,Tel); }
		}
		else if (Paint && Paint->Canvas)
		{
			MfdTray(*Paint, 24.f, 92.f, 976.f, 288.f, MfdNominal);
			SpaceUi::Label(*Paint, TEXT("NAVIGATION & QUANTUM JUMP DRIVE"), 44.f, 108.f, 14.f, MfdDim);
			const bool bProfile = Tel.TerrainProfileM.Num()>1;
			const float Span = bProfile ? 422.f : 920.f;
			if (bProfile) { DrawGroundProfile(*Paint,Tel); }
			MfdFitLabel(*Paint,TEXT("TO   ")+Tel.RouteDestination.ToUpper(),44.f,140.f,Span,44.f,26.f,MfdActive,FP::Left);
			MfdFitLabel(*Paint,FString::Printf(TEXT("%.0f M/S   /   %.0f M   /   %s"),
				Tel.SpeedMps, Tel.AltitudeM, Tel.bCoupledFlight ? TEXT("COUPLED") : TEXT("DECOUPLED")),
				44.f,187.f,Span,32.f,17.f,MfdNominal,FP::Left);
			SpaceUi::Label(*Paint, FString::Printf(TEXT("QUANTUM FUEL  %.0f%%"), Tel.JumpFuel01 * 100.f), 44.f, 236.f, 14.f, MfdNominal);
			SpaceUi::Meter(*Paint, 44.f, 260.f, Span, 16.f, Tel.JumpFuel01, MfdNominal, 24);
			SpaceUi::Label(*Paint, FString::Printf(TEXT("JUMP SPOOL  %.0f%%"), Tel.JumpCharge01 * 100.f), 44.f, 300.f, 14.f, MfdCaution);
			SpaceUi::Meter(*Paint, 44.f, 324.f, Span, 16.f, Tel.JumpCharge01, MfdCaution, 24);
		}

		const FString Status = Tel.bJumping ? FString(TEXT("JUMP IN PROGRESS"))
			: !Tel.JumpStatus.IsEmpty() ? Tel.JumpStatus : FString(TEXT("SPOOL JUMP DRIVE"));
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_spool"), Status,
			24.f, 408.f, 474.f, 104.f, MfdCaution, Tel.bAtHelm && !Tel.bJumping && Tel.JumpStatus.IsEmpty(), Tel.bJumping,
			HoveredId == TEXT("mfd_nav_spool"),
			[Cmd]() { if (Cmd.SpoolJump) { Cmd.SpoolJump(); } });
		AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_coupled"),
			Tel.bCoupledFlight ? TEXT("FLIGHT: COUPLED (IFCS)") : TEXT("FLIGHT: DECOUPLED (NEWTONIAN)"),
			526.f, 408.f, 474.f, 104.f, MfdNominal, true, Tel.bCoupledFlight,
			HoveredId == TEXT("mfd_nav_coupled"),
			[Cmd, Cur = Tel.bCoupledFlight]() { if (Cmd.SetCoupledFlight) { Cmd.SetCoupledFlight(!Cur); } });
		if (!Tel.CourseAction.IsEmpty())
		{
			AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_course"), Tel.CourseAction,
				24.f, 530.f, Tel.bOnCourse || !Tel.ReturnAction.IsEmpty() ? 474.f : 976.f, 76.f, MfdNominal, Tel.bCanRunCourse, false,
				HoveredId == TEXT("mfd_nav_course"),
				[Cmd]() { if (Cmd.SetFlightCourse) { Cmd.SetFlightCourse(true); } });
			if (Tel.bOnCourse)
			{
				AddMfdButton(Tel,Paint, OutButtons, TEXT("mfd_nav_end"), TEXT("LEAVE COURSE"),
					526.f, 530.f, 474.f, 76.f, MfdCaution, true, false, HoveredId == TEXT("mfd_nav_end"),
					[Cmd]() { if (Cmd.SetFlightCourse) { Cmd.SetFlightCourse(false); } });
			}
			else if (!Tel.ReturnAction.IsEmpty())
			{
				const bool bActive = Tel.ReturnChart.IsValid();
				AddMfdButton(Tel,Paint,OutButtons,TEXT("mfd_nav_return"),Tel.ReturnAction,
					526.f,530.f,474.f,76.f,bActive ? MfdCaution : MfdGreen,Tel.bAtHelm,bActive,
					HoveredId==TEXT("mfd_nav_return"),
					[Cmd,bActive]() { if (Cmd.SetReturnGuidance) { Cmd.SetReturnGuidance(!bActive); } });
			}
		}
	}
}

const TCHAR* SpaceInstruments::MfdPageShortLabel(const ESpaceMfdPage Page)
{
	switch (Page)
	{
	case ESpaceMfdPage::Power:      return TEXT("PWR");
	case ESpaceMfdPage::Shields:    return TEXT("SHD");
	case ESpaceMfdPage::Weapons:    return TEXT("WEP");
	case ESpaceMfdPage::Heat:       return TEXT("HEAT");
	case ESpaceMfdPage::SelfStatus: return TEXT("STS");
	case ESpaceMfdPage::Target:     return TEXT("TGT");
	case ESpaceMfdPage::Comms:      return TEXT("COM");
	case ESpaceMfdPage::Nav:        return TEXT("NAV");
	default:                        return TEXT("MFD");
	}
}

const TCHAR* SpaceInstruments::MfdPageTitle(const ESpaceMfdPage Page)
{
	switch (Page)
	{
	case ESpaceMfdPage::Power:      return TEXT("POWER MANAGEMENT");
	case ESpaceMfdPage::Shields:    return TEXT("SHIELD EMITTERS");
	case ESpaceMfdPage::Weapons:    return TEXT("WEAPONS & TURRETS");
	case ESpaceMfdPage::Heat:       return TEXT("THERMAL & COOLERS");
	case ESpaceMfdPage::SelfStatus: return TEXT("SELF STATUS & ACTUATORS");
	case ESpaceMfdPage::Target:     return TEXT("LOCAL CONTACTS");
	case ESpaceMfdPage::Comms:      return TEXT("COMMS & ATC");
	case ESpaceMfdPage::Nav:        return TEXT("NAV & FLIGHT SYSTEMS");
	default:                        return TEXT("MULTI-FUNCTION DISPLAY");
	}
}

void SpaceInstruments::RenderInteractiveMfd(
	const FSpacePaint* Paint,
	const ESpaceMfdPage Page,
	const FSpaceMfdTelemetry& Telemetry,
	const FSpaceMfdCommands& Commands,
	const FString& HoveredButtonId,
	const TFunction<void(ESpaceMfdPage)>& OnSelectPage,
	TArray<FSpaceScreenButton>& OutButtons)
{
	using namespace SpaceMfdDetail;

	if (Paint && Paint->Canvas && Telemetry.bWyvernFaceplate)
	{
		Panorama::Bed(*Paint);
	}
	else if (Paint && Paint->Canvas)
	{
		Paint->Rect(0.f, 0.f, DisplayW, DisplayH, MfdBg);
		Paint->Rect(0.f, 0.f, DisplayW, 68.f, MfdBarBg);
		Paint->Line(0.f, 68.f, DisplayW, 68.f, MfdLine, 2.f);
	}

	// Shared hit map for the eight pages, including when unleased.
	constexpr int32 PageCount = static_cast<int32>(ESpaceMfdPage::Count);
	const float TabGap = 8.f;
	const float TabMarginX = 24.f;
	const float TabW = (DisplayW - 2.f * TabMarginX - TabGap * (PageCount - 1)) / static_cast<float>(PageCount);
	for (int32 i = 0; i < PageCount; ++i)
	{
		const ESpaceMfdPage TabPage = static_cast<ESpaceMfdPage>(i);
		const FString TabId = FString::Printf(TEXT("mfd_tab_%d"), i);
		const float TX = TabMarginX + i * (TabW + TabGap);
		const bool bCur = (TabPage == Page);
		AddMfdButton(
			Telemetry,Paint, OutButtons, TabId, MfdPageShortLabel(TabPage),
			TX, 12.f, TabW, 44.f, bCur ? MfdActive : MfdNominal, true, bCur,
			HoveredButtonId == TabId,
			[OnSelectPage, TabPage]()
			{
				if (OnSelectPage)
				{
					OnSelectPage(TabPage);
				}
			}, i);
	}

	switch (Page)
	{
	case ESpaceMfdPage::Power:
		DrawPowerPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Shields:
		DrawShieldsPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Weapons:
		DrawWeaponsPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Heat:
		DrawHeatPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::SelfStatus:
		DrawSelfStatusPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Target:
		DrawTargetPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Comms:
		DrawCommsPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	case ESpaceMfdPage::Nav:
		DrawNavPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	default:
		DrawPowerPage(Paint, Telemetry, Commands, HoveredButtonId, OutButtons);
		break;
	}
}
