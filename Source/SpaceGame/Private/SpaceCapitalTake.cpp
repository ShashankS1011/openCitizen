#include "SpaceCapitalTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceCounterVisit.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace CapitalTake
{
	// Surveyed in Tools/sites/city_gen_v2/capital/plan.py. Coordinates
	// are in the local ferry approach frame, in metres.
	constexpr double Pier = 1.44;
	constexpr double Deck = 9.36;
	constexpr double Top = 17.28;
	constexpr double Car = -64.863;
	constexpr double Outer = -439.;

	static FVector Feet(const ASpaceCharacter& Walker, const FVector& Up)
	{
		return Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

bool FSpaceCapitalTake::Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note)
{
	using namespace CapitalTake;
	*this = FSpaceCapitalTake();
	Id = Scenario;
	Station = &City;
	Up = City.GetActorUpVector();
	if (Id >= 178) { return BeginGarden(City,Start,Facing,Note); }
	FVector Origin, Inward, Office, Bar, OuterDeck, Unused;
	if (City.Pads().Num() != 17 || !City.PlayerSpot(TEXT("quay_pier"), Origin, Inward)
		|| !City.PlayerSpot(TEXT("quay_office"), Office, Unused) || !City.PlayerSpot(TEXT("quay_lantern"), Bar, Unused)
		|| !City.PlayerSpot(TEXT("quay_outer"), OuterDeck, Unused))
	{
		Note = TEXT("Missing Capital Quay pads or passenger starts");
		return false;
	}
	// Site authored Y is reflected. Derive unit axes from the stop mark
	// to keep the whole tour valid while the planet turns.
	const FVector East = -FVector::VectorPlaneProject(Inward,Up).GetSafeNormal();
	const FVector North = FVector::CrossProduct(East,Up);
	auto At = [&](double X, double Y, double Z) { return Origin + (East*X + North*Y + Up*Z)*100.; };
	if (FVector::Dist(At(Outer,-54.946,Deck), OuterDeck) > 9.)
	{
		Note = TEXT("Spice Pier transfer frame does not match the capital berth");
		return false;
	}
	auto Stop = [&](const FVector& Floor, const FVector& Face, double Hold, const TCHAR* Photo = TEXT(""),
		EEvent Event = EEvent::Foot)
	{
		FMark& M = Path.AddDefaulted_GetRef();
		M.At = Floor;
		M.Face = Face;
		M.Hold = Hold;
		M.Photo = Photo;
		M.Event = Event;
	};
	auto Via = [&](double X, double Y, double Z) { Stop(At(X,Y,Z),FVector::ZeroVector,0.); };
	if (Id == 156)
	{
		Note = TEXT("Spice Pier / ferry mark to the harbour office");
		Stop(Origin,At(-47.,0.,7.79),1.71,TEXT("quay_156_ferry.png"));
		Via(-20.11,0.,0.);
		Via(-23.539,0.,Pier);
		Stop(At(-29.86,0.,Pier),At(-53.,0.,Pier+3.214),1.31,TEXT("quay_156_bridge.png"));
		Stop(At(-43.84,0.,Pier),At(-58.,3.16,Pier+2.39),1.37,TEXT("quay_156_lobby.png"));
		Via(-50.32,0.,Pier);
		Counter = At(-51.84,6.773,Pier);
		Stop(Office,Counter+Up*153.,2.46);
	}
	else if (Id <= 159)
	{
		Lift = City.Elevators().IndexOfByPredicate([](const auto& C) { return C.ShaftId == TEXT("Lantern Express"); });
		if (Lift == INDEX_NONE || !City.Elevators()[Lift].CabMesh || !City.Elevators()[Lift].CabMesh->GetStaticMesh()
			|| City.Elevators()[Lift].Stops.Num() != 3)
		{
			Note = TEXT("Missing Lantern Express passenger car");
			return false;
		}
		constexpr double Floors[] = {Pier, Deck, Top};
		From = Id-157;
		To = (From+1)%3;
		const double A = Floors[From], B = Floors[To];
		const FVector Door = At(Car+1.62,0.,A+1.496);
		Exit = East;
		Stop(At(-57.68,0.,A),Door+Up*67.,1.15);
		Stop(At(-61.37,0.,A),Door,.53,TEXT(""),EEvent::Call);
		Stop(At(Car,0.,A),At(-59.7,0.,A+1.491),.61,TEXT(""),EEvent::Ride);
		Stop(At(Car,0.,B),At(-53.,0.,B+1.713),.57);
		Via(-60.28,0.,B);
		if (To == 1)
		{
			Note = TEXT("Lantern Express / arrivals to the capital gates");
			Via(-56.146,0.,B);
			Via(-56.146,-6.11,B);
			Stop(At(-56.146,-12.344,B),At(-65.,-13.359,B+2.341),1.344,TEXT("quay_157_readers.png"));
			Via(-56.146,-22.53,B);
			Stop(At(-55.,-27.776,B),At(-55.,-39.34,B+1.827),1.233,TEXT("quay_157_directory.png"));
			Stop(At(-55.,-34.,B),At(-66.459,-29.925,B+1.714),1.37,TEXT("quay_157_parcels.png"));
			Stop(At(-55.,-34.,B),At(-89.,-33.83,B+2.709),1.937);
		}
		else if (To == 2)
		{
			Note = TEXT("Lantern Express / to the Lantern Room counter");
			Stop(At(-59.886,0.,B),At(-53.719,-2.641,B+3.043),1.53,TEXT("quay_158_orbits.png"));
			Stop(At(-55.,0.,B),At(-55.,6.,B+1.985),1.13,TEXT("quay_158_salon.png"));
			Counter = At(-55.,6.36,B);
			Stop(Bar,Counter+Up*151.,2.463);
		}
		else
		{
			Note = TEXT("Lantern Express / the non-stop descent to Spice Pier");
			Via(-56.146,0.,B);
			Stop(At(-50.32,0.,B),At(-50.32,-15.,B+7.),1.61,TEXT("quay_159_ascent.png"));
			Via(-43.8,0.,B);
			Stop(At(-29.,0.,B),At(6.,-.154,2.613),1.88);
		}
	}
	else if (Id == 160)
	{
		Note = TEXT("Capital express / to Ember 05 and the apron");
		Stop(At(-56.146,-11.188,Deck),At(-65.419,-13.35,Deck+2.66),1.45,TEXT("quay_160_departures.png"));
		Via(-56.146,-19.85,Deck);
		Stop(At(-62.853,-19.85,Deck),At(-65.1,-19.85,Deck+1.379),1.38,TEXT("quay_160_out.png"),EEvent::Reader);
		Stop(At(Outer,-48.48,Deck),At(Outer,-83.,Deck+3.239),1.886,TEXT("quay_160_gate.png"));
		Stop(At(Outer,-54.946,Deck),At(Outer+11.8,-59.124,Deck+1.721),1.512,TEXT("quay_160_supplies.png"));
		// Stop outside the swept footprint even with a full-size visitor.
		Stop(At(Outer,-57.37,Deck),At(Outer,-119.,Deck+6.411),2.12);
	}
	else
	{
		Note = TEXT("Capital express / Ember hangar screen, return reader and stairs");
		Stop(At(Outer,-56.,Deck),At(Outer,-41.,Deck+3.22),1.184,TEXT("quay_161_entry.png"));
		Via(Outer,-45.769,Deck);
		Stop(At(Outer-1.978,-46.325,Deck),At(Outer-3.521,-46.325,Deck+1.45),1.317,TEXT("quay_161_hangar.png"),EEvent::Hangar);
		Via(Outer,-45.769,Deck);
		Stop(At(Outer+2.036,-45.769,Deck),At(Outer+3.925,-45.769,Deck+1.379),1.271,TEXT("quay_161_back.png"),EEvent::Reader);
		Stop(At(-57.392,-18.37,Deck),At(-56.,-3.,Deck+1.981),1.781,TEXT("quay_161_arrival.png"));
		Via(-56.146,-22.53,Deck);
		Stop(At(-50.32,-22.53,Deck),At(-50.32,-7.,Deck-4.07),1.248,TEXT("quay_161_descent.png"));
		for (int32 Flight = 2; Flight >= 0; --Flight)
		{
			const double Y = -2.37-6.762*Flight;
			Via(-50.32,Y-5.392,Pier+2.64*(Flight+1));
			Via(-50.32,Y,Pier+2.64*Flight);
		}
		Via(-50.32,0.,Pier);
		Stop(At(-47.39,0.,Pier),At(-13.,0.,Pier+2.227),1.53);
	}
	Start = Path[0].At;
	Facing = (Path[0].Face-Start-Up*157.).GetSafeNormal();
	Last = Start;
	return true;
}

void FSpaceCapitalTake::Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	ASpaceCharacter::FCommands Input;
	ASpaceSite* City = Station.Get();
	if (!City || !Path.IsValidIndex(Leg)) { Walker.Script = Input; return; }
	const auto& Mark = Path[Leg];
	const FVector Eye = Walker.InteractionHeadCm();
	const FVector Foot = CapitalTake::Feet(Walker,Up);
	const FVector View = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(View,Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up,Ahead);
	const FString Prompt = Walker.FocusPrompt();
	auto Next = [&]()
	{
		++Leg;
		Dwell = 0.;
		bArrived = false;
	};
	auto Shot = [&](const FString& File)
	{
		if (File.IsEmpty() || PhotoLeg == Leg || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Directory,true);
		FScreenshotRequest::RequestScreenshot(Directory / File,false,false);
		PhotoLeg = Leg;
	};

	// Never count a transfer towards the walked distance, or feed input
	// into the fade. Only accept the matching return or departure point.
	if (Mark.Event == EEvent::Reader && bTicket)
	{
		const double Error = FVector::Dist(Foot, Path[Leg+1].At);
		if (Error < 58.)
		{
			GateError = Error;
			Last = Foot;
			Next();
		}
		Walker.Script = Input;
		return;
	}
	const FVector Delta = FVector::VectorPlaneProject(Mark.At-Foot, Up);
	const FVector Previous = Leg > 0 ? Path[Leg-1].At : Mark.At;
	const FVector Flat = FVector::VectorPlaneProject(Mark.At-Previous,Up);
	const double T = FMath::Clamp(FVector::DotProduct(Foot-Previous,Flat)/FMath::Max(1.,Flat.SizeSquared()),0.,1.);
	if (Mark.Event != EEvent::Ride || !bRide)
	{
		// The first marks on either side of a transfer have no shared
		// walking segment. They are real floor checks at the destination.
		const FVector Check = Leg>0 && (Path[Leg-1].Event==EEvent::Reader || Path[Leg-1].Event==EEvent::Ride)
			? Mark.At : Previous + T*(Mark.At-Previous);
		const double Z = FVector::DotProduct(Foot-Check, Up);
		WorstFloor = FMath::Max(WorstFloor,FMath::Abs(Z));
	}
	Travel += FVector::VectorPlaneProject(Foot-Last,Up).Size();
	Last = Foot;
	const bool bLook = Mark.Hold > 0.;
	bArrived |= Delta.Size() < (bLook ? 9. : 15.);
	FVector Target = View;
	if (!bArrived)
	{
		const FVector Direction = Delta.GetSafeNormal();
		const double Slope = FVector::DotProduct(Mark.At-Previous,Up)/FMath::Max(1.,Flat.Size());
		const double Speed = FMath::Clamp(Delta.Size() / (bLook ? 57. : 38.),.212,1.);
		Input.bWalk = true;
		Input.Forward = FVector::DotProduct(Direction,Ahead)*Speed;
		Input.Right = FVector::DotProduct(Direction,Right)*Speed;
		Target = (Direction + Up * (Slope*.56-.034)).GetSafeNormal();
	}
	if (bLook && (bArrived || Delta.Size() < 124.) && Mark.Event != EEvent::Ride)
	{
		Target = (Mark.Face-Eye).GetSafeNormal();
	}
	if (bArrived)
	{
		if (Mark.Event == EEvent::Ride || Mark.Event == EEvent::Call)
		{
			if (!City->Elevators().IsValidIndex(Lift)) { Walker.Script = Input; bRider = false; return; }
			const auto& Car = City->Elevators()[Lift];
			const int32 Stop = Car.CurrentStopIdx;
			const bool bOpen = !Car.bMoving && Car.Stops.IsValidIndex(Stop) && Car.CabDoorOpenAlpha>.99f
				&& Car.Stops[Stop].OuterDoorOpenAlpha>.99f && !Car.bCabDoorsBlocking && !Car.Stops[Stop].bOuterDoorsBlocking;
			if (Mark.Event == EEvent::Call)
			{
				if (FVector::DotProduct(View, Target) > .991) { Dwell += Dt; }
				if (Id >= 178 && Dwell > .71) { Shot(FString::Printf(TEXT("garden_%d_call.png"),Id)); }
				if (Dwell > Mark.Hold && Stop == From && bOpen) { Next(); }
				else if (Dwell > Mark.Hold && Stop != From && !Car.bMoving && !bCall
					&& (Prompt.StartsWith(TEXT("CALL ELEVATOR ->")) ||
						(Car.Stops.IsValidIndex(From) && Prompt==FString::Printf(TEXT("Call lift to %s"),*Car.Stops[From].Label))))
				{
					bCall = true;
					Input.bUse = true;
				}
			}
			else
			{
				const FVector Local = City->GetActorTransform().InverseTransformPositionNoScale(Foot);
				WorstSlip = FMath::Max(WorstSlip,FMath::Abs(Local.Z-Car.CurrentZLocalCm));
				bRider &= City->IsInsideElevator(Walker.GetActorLocation());
				Phases |= 1 << static_cast<int32>(Car.Phase);
				Target = (Exit - Up*.053).GetSafeNormal();
				if (bRide)
				{
					WorstDrift = FMath::Max(WorstDrift,FVector::Dist2D(Local,OnBoard));
					Ride = FMath::Max(Ride,FMath::Abs(Car.CurrentZLocalCm-Car.Stops[From].ZLocalM*100.));
				}
				if (Car.bMoving)
				{
					bMoved = true;
					Dwell = 0.;
					if (Car.Phase == ASpaceSite::EElevatorPhase::Moving)
					{
						bSealed &= Car.CabDoorOpenAlpha < .001f && Car.bCabDoorsBlocking;
						for (const auto& Landing : Car.Stops)
						{
							bSealed &= Landing.OuterDoorOpenAlpha < .001f && Landing.bOuterDoorsBlocking;
						}
						// The glazed back and sides are actual windows in the car
						// and the shaft. Turn using the ordinary player controls.
						Target = (-Exit + FVector::CrossProduct(Exit,Up)*.577 - Up*.081).GetSafeNormal();
						if (Car.TravelElapsedSec > 1.32)
						{
							Shot(FString::Printf(TEXT("%s_%d_cabin.png"), Id>=178 ? TEXT("garden") : TEXT("quay"), Id));
						}
					}
				}
				else if (bOpen && FVector::DotProduct(View,Target) > .987)
				{
					Dwell += Dt;
					if (!bRide && Stop==From && Dwell > Mark.Hold && Prompt.StartsWith(TEXT("ELEVATOR ->")))
					{
						OnBoard = Local;
						bRide = true;
						Input.bUse = true;
					}
					else if (bMoved && Stop==To && Dwell > Mark.Hold) { Next(); }
				}
			}
		}
		else if (!bLook) { Next(); }
		else if (FVector::DotProduct(View,Target)>.99)
		{
			Dwell += Dt;
			if (Dwell > Mark.Hold*.671) { Shot(Mark.Photo); }
			if (Mark.Event == EEvent::Hangar)
			{
				bDisplay |= Prompt.Contains(TEXT("TERMINAL"));
			}
			if (Dwell > Mark.Hold)
			{
				if (Mark.Event == EEvent::Reader)
				{
					const TCHAR* Destination = Id==160 ? TEXT("express to Ember 05") : TEXT("Return to Capital Quay terminal");
					if (Prompt.Contains(Destination) && Walker.IsFocusingOn(City))
					{
						Input.bUse = true;
						bTicket = true;
					}
				}
				else { Next(); }
			}
		}
	}
	const double Limit = 2.416*Dt;
	auto Pitch = [this](const FVector& Direction) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(Direction,Up),-1.,1.)); };
	Input.YawRad = FMath::Clamp(FMath::Atan2(FVector::DotProduct(Target,Right), FVector::DotProduct(Target,Ahead)), -Limit, Limit);
	Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(View), -Limit, Limit);
	Walker.Script = Input;
}

bool FSpaceCapitalTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	Walker.Script = ASpaceCharacter::FCommands();
	const ASpaceSite* City = Station.Get();
	if (!City || Path.IsEmpty()) { return false; }
	const FVector Foot = CapitalTake::Feet(Walker,Up);
	const FVector Delta = Foot - Path.Last().At;
	const double XY = FVector::VectorPlaneProject(Delta,Up).Size();
	const double Z = FVector::DotProduct(Delta,Up);
	const double Dot = FVector::DotProduct(Walker.LookDirection(),(Path.Last().Face-Walker.InteractionHeadCm()).GetSafeNormal());
	constexpr double MinimumWalk[] = {51.,35.,17.,33.,21.,41.};
	constexpr double GardenWalk[] = {55.,20.,40.,24.,83.};
	const double Required = Id >= 178 ? GardenWalk[Id-178] : MinimumWalk[Id-156];
	bool bResult = Finished() && XY < 34. && FMath::Abs(Z) < 19. && WorstFloor < 34. && Dot > .965
		&& Travel > 100.*Required && !Walker.GetCharacterMovement()->IsFalling();
	Note += FString::Printf(TEXT(", walked=%d/%d path=%.1fm XY=%.1f cm Z=%+.1f cm max_floor=%.1f cm view=%.3f prompt=%s"),
		Leg,Path.Num(),Travel*.01,XY,Z,WorstFloor,Dot,*Walker.FocusPrompt());
	if (Lift != INDEX_NONE)
	{
		const double Expected = (Id >= 178 ? (To == 0 ? 55.641 : 48.28) : (To == 0 ? 15.84 : 7.92))*100.;
		const bool bLanded = bResult && bRide && bMoved && bRider && bSealed && Phases==63
			&& FMath::Abs(Ride-Expected)<1. && WorstSlip < 24. && WorstDrift < 25.;
		Note += FString::Printf(TEXT(", lift=%d-%d landed=%d call=%d phases=%d sealed=%d aboard=%d rise=%.2fm slip=%.1fcm drift=%.1fcm"),
			From,To,bLanded,bCall,Phases,bSealed,bRider,.01*Ride,WorstSlip,WorstDrift);
		bResult &= bLanded;
	}
	if (Id >= 178 && Id <= 182)
	{
		constexpr const TCHAR* Destinations[] = {TEXT("archive"),TEXT("flowers"),TEXT("graft"),TEXT("sundial"),TEXT("balcony")};
		constexpr const TCHAR* Roles[] = {TEXT("worker"),TEXT("merchant"),TEXT("trader"),TEXT("bartender")};
		if (Id < 182) { bResult &= SpaceCounterVisit::Validate(*City,Walker,Roles[Id-178],Counter,Note); }
		Note += FString::Printf(TEXT(", %s=%d"), Destinations[Id-178],bResult);
	}
	if (Id == 156 || Id == 158)
	{
		const bool bService = SpaceCounterVisit::Validate(*City,Walker,Id==156 ? TEXT("dock_master") : TEXT("bartender"),Counter,Note);
		Note += FString::Printf(TEXT(", %s=%d"), Id==156 ? TEXT("office") : TEXT("lantern"), bService);
		bResult &= bService;
	}
	if (Id == 160 || Id == 161)
	{
		const bool bTravel = bResult && bTicket && GateError >= 0. && GateError < 42.;
		Note += FString::Printf(TEXT(", express=%s delivered=%d drift=%.1fcm screen=%d"), Id==160 ? TEXT("out") : TEXT("back"),
			bTravel,GateError,bDisplay);
		bResult &= bTravel && (Id == 160 || bDisplay);
	}
	return bResult;
}
