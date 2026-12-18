#include "SpaceSaffronTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceCounterVisit.h"
#include "SpaceGameMode.h"
#include "SpaceSaffronRun.h"
#include "SpaceSaffronStories.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace SaffronTour
{
	static FVector Feet(const ASpaceCharacter& Walker, const FVector& Up)
	{
		return Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	static constexpr const TCHAR* Markers[] = {
		TEXT("saffron_bakery"), TEXT("saffron_clinic"), TEXT("saffron_agent"), TEXT("saffron_coast"),
		TEXT("saffron_start"), TEXT("saffron_gallery"), TEXT("saffron_lane"), TEXT("saffron_express"),
		TEXT("saffron_gallery"), TEXT("quay_gallery"), TEXT("saffron_arcade")
	};
	static constexpr const TCHAR* Results[] = {
		TEXT("pastry"), TEXT("intake"), TEXT("clerk"), TEXT("train"),
		TEXT("spice"), TEXT("lantern"), TEXT("kitchen"), TEXT("return"),
		TEXT("records"), TEXT("parcels"), TEXT("visitors")
	};
	static constexpr int32 Slot(int32 Id) { return Id >= 174 ? Id-174+8 : Id-162; }
}

const TCHAR* FSpaceSaffronTake::Service(int32 Stage)
{
	if (Stage == 163) { return TEXT("medbay_medic"); }
	if (Stage == 164 || Stage == 175 || Stage == 178) { return TEXT("worker"); }
	if (Stage == 167 || Stage == 174 || Stage == 179) { return TEXT("merchant"); }
	if (Stage == 177 || Stage == 180) { return TEXT("trader"); }
	return TEXT("bartender");
}

const TCHAR* FSpaceSaffronTake::Story(int32 Stage)
{
	switch (Stage)
	{
	case 162: return SpaceStories::QuayBaker.Opening;
	case 164: return SpaceStories::CoastLine.Opening;
	case 167: return SpaceStories::LampMarket.Opening;
	case 168: return SpaceStories::SaffronKitchen.Opening;
	case 174: return SpaceStories::RedVinyl.Opening;
	case 175: return SpaceStories::LostParcels.Opening;
	case 177: return SpaceStories::Market.Opening;
	case 178: return SpaceStories::SeedLedger.Opening;
	case 179: return SpaceStories::NightBloom.Opening;
	case 180: return SpaceStories::GraftRoom.Opening;
	case 181: return SpaceStories::GlassRoof.Opening;
	default: return TEXT("");
	}
}

bool FSpaceSaffronTake::Begin(int32 Scenario, ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note)
{
	using namespace SaffronTour;
	*this = FSpaceSaffronTake();
	Id = Scenario;
	int32 OrderStage = INDEX_NONE;
	bFinishDrink = Id == 166 || ((Id == 162 || Id == 168)
		&& FParse::Value(FCommandLine::Get(), TEXT("OrderAt="), OrderStage) && OrderStage == Id);
	Station = &City;
	Up = City.GetActorUpVector();
	if (!IsScenario(Id) || !City.SaffronRun() || !City.PlayerSpot(Markers[Slot(Id)], Start, Facing))
	{
		Note = TEXT("The Saffron market or a station is missing");
		return false;
	}
	Note = Markers[Slot(Id)];
	auto At = [&](double X, double Y, double Z) { return City.ToWorld({X,Y,Z}); };
	auto Local = [&](double X, double Y, double H, double Yaw)
	{
		return [X,Y,H,Yaw,&At](double A, double B, double C = 0.)
		{
			const double Radians = FMath::DegreesToRadians(Yaw);
			const double U = FMath::Cos(Radians), V = FMath::Sin(Radians);
			return At(X+A*U-B*V,Y+A*V+B*U,H+C);
		};
	};
	const auto Cafe = Local(161.361,214.123,6.476,186.16);
	const auto Med = Local(259.883,264.289,6.476,6.16);
	const auto Cap = Local(19.04,450.02,7.5,358.17);
	const auto Neon = Local(-390.49,734.6,19.29,49.63);
	auto Stop = [&](FVector P, FVector Face, double Hold, const TCHAR* File = TEXT(""), EAction Action = EAction::Foot)
	{
		FMark& M = Path.AddDefaulted_GetRef();
		M.At = P;
		M.Face = Face;
		M.Photo = File;
		M.Hold = Hold;
		M.Action = Action;
	};
	auto Via = [&](FVector P) { Stop(P,FVector::ZeroVector,0.); };
	auto ServiceStop = [&](FVector P, FVector Server)
	{
		Post = Server;
		const double Aim = Id == 175 || Id == 167 ? 128. : (Id == 164 || Id == 174 ? 134. : 146.);
		Stop(P,Post+Up*Aim,2.67);
	};
	const FVector Landing = At(-361.08,734.725,20.52);
	const FVector Base = At(-361.08,728.087,17.64);
	if (Id == 162)
	{
		Stop(Start,Cafe(-1.211,2.81,1.782),1.66,TEXT("saffron_162_bakery.png"));
		Via(Cafe(1.15,-2.681));
		ServiceStop(Cafe(.623,1.071),Cafe(.663,2.889));
	}
	else if (Id == 163)
	{
		Stop(Start,Med(-2.33,-.47,1.377),1.713,TEXT("saffron_163_reception.png"));
		Via(Med(.0,-5.3));
		ServiceStop(Med(-1.063,.311),Med(-1.25,2.));
	}
	else if (Id == 164)
	{
		Stop(Start,Cap(-3.438,-5.221,1.913),1.52,TEXT("saffron_164_concourse.png"));
		Via(Cap(-.4,-7.55));
		Via(Cap(-4.,-7.689));
		ServiceStop(Cap(-5.94,-7.748),Cap(-5.94,-5.603));
	}
	else if (Id == 165)
	{
		Stop(Start,Cap(-2.,-5.898,1.861),1.23);
		Stop(Cap(-4.,-7.689),Cap(-4.,-6.27,1.02),1.21,TEXT("saffron_165_reader.png"),EAction::Fare);
		Stop(Neon(-.4,-7.55),Neon(.0,-16.1,1.56),1.36,TEXT("saffron_165_exit.png"));
		Via(Neon(.0,-8.83));
		Stop(Neon(1.82,-9.659,-.024),At(-380.615,728.831,20.676),1.852);
	}
	else if (Id == 166)
	{
		Stop(Start,Neon(1.772,-12.312,1.762),1.38);
		Via(Neon(.0,-8.83));
		Stop(Neon(1.82,-9.659,-.024),At(-380.615,728.831,20.676),.91,
			TEXT("saffron_166_start.png"),EAction::Card);
		Via(Neon(.0,-11.492,-.024));
		Via(Neon(.0,-12.685,-.024));
		Via(Neon(.0,-16.685,-1.65));
		Via(At(-369.835,723.98,17.64));
		Stop(At(-365.444,725.99,17.64),At(-361.08,730.1,21.221),.37,TEXT("saffron_166_steps.png"));
		// Follow the right-hand timber strip on the 3.95 m stair. The
		// main pedestrian route runs down the centre, with the viewing
		// places on our left. This lane is surveyed through both flights.
		constexpr double Runner=-360.2;
		Via(At(Runner,726.396,17.64));
		Via(At(Runner,728.087,17.64));
		Via(At(Runner,734.045,20.52));
		Via(At(Runner,735.405,20.52));
		Via(At(Runner,741.694,23.56));
		Via(At(Runner,743.054,23.56));
		Via(At(Runner,749.012,26.44));
		Stop(At(Runner,751.21,26.44),At(-361.08,761.61,29.916),.35,TEXT("saffron_166_bridge.png"));
		Via(At(Runner,769.31,26.44));
		Via(At(Runner,775.124,23.64));
		Via(At(Runner,781.53,23.64));
		Via(At(-354.39,781.53,23.67));
		Via(At(-352.312,781.53,23.67));
		const FVector Guest = At(-351.305,782.622,23.67);
		Post = At(-350.824,784.412,23.67);
		Stop(Guest,At(-352.312,784.36,25.088),1.33,TEXT("saffron_166_timer.png"),EAction::Plate);
		// Observe the guest's automatic step to the real handover
		// ledge. Additional walking input would cancel the order.
		Stop(At(-351.128,782.787,23.67),Post+Up*129.,3.2,TEXT(""),EAction::Tea);
	}
	else if (Id == 167)
	{
		Stop(Start,At(-361.08,734.045,22.67),1.22);
		Via(Base);
		Via(At(-361.08,734.045,20.52));
		Stop(Landing,At(-353.25,734.725,22.19),1.39,TEXT("saffron_167_house.png"));
		Via(At(-353.108,734.725,20.52));
		Via(At(-353.108,735.696,20.52));
		Stop(At(-351.901,735.696,20.52),At(-350.08,735.696,22.05),1.62,TEXT("saffron_167_gallery.png"),EAction::Balcony);
		Via(At(-353.108,735.696,20.52));
		Via(At(-353.108,734.725,20.52));
		Via(Landing);
		Via(At(-361.08,734.045,20.52));
		Via(Base);
		Via(At(-361.08,726.396,17.64));
		Stop(At(-365.444,725.99,17.64),At(-368.111,733.416,19.687),1.22,TEXT("saffron_167_lamps.png"));
		Via(At(-365.444,730.8,17.64));
		ServiceStop(At(-367.449,730.8,17.64),At(-369.7,730.8,17.64));
	}
	else if (Id == 168)
	{
		Stop(Start,At(-369.224,777.978,25.94),1.593,TEXT("saffron_168_pavilion.png"));
		Stop(At(-361.08,781.53,23.64),At(-344.11,781.53,26.528),1.538,TEXT("saffron_168_lane.png"));
		Via(At(-354.39,781.53,23.67));
		Via(At(-352.312,781.53,23.67));
		ServiceStop(At(-350.957,782.614,23.67),At(-350.824,784.412,23.67));
	}
	else if (Id == 174)
	{
		Stop(Start,At(-361.08,743.152,26.12),1.21);
		Via(Base);
		Via(At(-361.08,734.045,20.52));
		Via(At(-361.08,735.405,20.52));
		Via(At(-361.08,741.694,23.56));
		Stop(At(-361.08,742.374,23.56),At(-353.25,742.374,25.18),1.593,TEXT("saffron_174_records.png"));
		Via(At(-353.108,742.374,23.56));
		Stop(At(-353.108,738.041,23.56),At(-350.427,738.233,25.14),1.42,TEXT("saffron_174_vinyl.png"));
		ServiceStop(At(-352.143,738.041,23.56),At(-350.158,738.219,23.56));
	}
	else if (Id == 175)
	{
		const auto Quay = Local(-682.307,-86.041,10.752,13.55);
		Stop(Start,Quay(-55.,-34.,1.843),.931);
		Via(Quay(-55.,-34.));
		Stop(Quay(-61.101,-34.),Quay(-66.459,-29.925,1.74),1.851,TEXT("saffron_175_luggage.png"));
		Via(Quay(-66.459,-34.));
		ServiceStop(Quay(-66.459,-32.085),Quay(-66.459,-29.925));
	}
	else if (Id == 176)
	{
		Stop(Start,At(-366.428,736.029,19.819),3.024,TEXT("saffron_176_lane.png"));
		Stop(At(-365.444,730.8,17.64),At(-369.67,732.173,19.33),2.687,TEXT("saffron_176_turner.png"));
		Stop(At(-365.444,737.,17.64),At(-371.192,737.203,19.386),3.558,TEXT("saffron_176_silk.png"));
		Stop(At(-365.444,742.959,17.64),At(-366.519,730.84,19.872),4.67);
	}
	else
	{
		Stop(Start,At(-344.54,781.427,25.681),1.77,TEXT("saffron_169_shops.png"));
		Via(At(-344.54,781.53,23.67));
		Via(At(-337.548,781.53,23.67));
		Stop(At(-337.548,783.164,23.67),At(-335.667,783.164,25.05),1.29,TEXT("saffron_169_gate.png"),EAction::Fare);
		Stop(At(191.729,246.342,6.36),At(162.,236.341,10.1),2.14);
	}
	Facing = (Path[0].Face-Start-Up*157.).GetSafeNormal();
	Last = Start;
	return true;
}

const ASpaceNpc* FSpaceSaffronTake::Serving() const
{
	return bOrdered ? Clerk.Get() : nullptr;
}

void FSpaceSaffronTake::Walk(ASpaceCharacter& Walker, const FString& Directory, double Dt)
{
	using namespace SpaceSaffron;
	ASpaceCharacter::FCommands Input;
	auto* City = Station.Get();
	const FSpaceSaffronRun* Run = City ? City->SaffronRun() : nullptr;
	if (!Run || !Path.IsValidIndex(Leg)) { Walker.Script = Input; return; }
	const auto& Mark = Path[Leg];
	const auto& Clock = Run->Progress();
	const FVector Foot = SaffronTour::Feet(Walker,Up);
	const FVector Eye = Walker.InteractionHeadCm();
	const FVector View = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(View,Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up,Ahead);
	const FString Prompt = Walker.FocusPrompt();

	if (Id == 176)
	{
		UntilNextSample -= Dt;
		if (UntilNextSample <= 0.)
		{
			UntilNextSample = .219;
			// Count walkers seen from this stroll. Hidden people, movement
			// behind walls, head turns and the player's own motion do not count.
			for (const auto& Resident : City->Folk())
			{
				ASpaceNpc* Person = Cast<ASpaceNpc>(Resident.Get());
				if (!IsValid(Person) || Person->IsHidden() || Person->IsDead() || !Person->BodyMesh()
					|| FVector::DistSquared(Person->FloorPoint(),Foot) > 2380.*2380.
					|| !Person->HasVisibleAppearance(.32f)) { continue; }
				const FVector Face = Person->TalkPoint();
				if (FVector::DotProduct((Face-Eye).GetSafeNormal(), View) < .62) { continue; }
				FCollisionQueryParams Query(SCENE_QUERY_STAT(SaffronVisitors),true,&Walker);
				Query.AddIgnoredActor(Person);
				if (Walker.GetWorld()->LineTraceTestByChannel(Eye,Face,ECC_Visibility,Query)) { continue; }
				auto* Sample = Strollers.FindByPredicate([Person](const FVisitor& V){ return V.Local.Get() == Person; });
				if (Sample)
				{
					Sample->MaxTravelCm = FMath::Max(Sample->MaxTravelCm,FVector::Dist(Sample->First,Person->FloorPoint()));
				}
				else
				{
					auto& StartRecord = Strollers.AddDefaulted_GetRef();
					StartRecord.Local = Person;
					StartRecord.First = Person->FloorPoint();
				}
			}
		}
	}

	// A preceding counter probe may have left a drink in hand. Finish
	// it by the ordinary sip action before the next order or timed run.
	if (bFinishDrink && Leg == 0 && !Walker.Drink().CanReceive())
	{
		if (!Walker.Drink().bOut) { Input.bToggleDrink = true; }
		else if (!Walker.Drink().IsSipping() && Walker.Drink().Remaining > 0) { Input.bFire = !bDrinkReset; }
		bDrinkReset = Input.bFire;
		Walker.Script = Input;
		return;
	}

	auto Next = [&]()
	{
		++Leg;
		Dwell = 0.;
		bArrived = false;
	};
	if (Mark.Action == EAction::Fare && bTicket)
	{
		const double Dist = FVector::Dist(Foot,Path[Leg+1].At);
		if (Dist < 55.) { GateError = Dist; Last = Foot; Next(); }
		Walker.Script = Input;
		return;
	}
	const FVector Prev = Leg == 0 || Path[Leg-1].Action == EAction::Fare ? Mark.At : Path[Leg-1].At;
	const FVector PathXY = FVector::VectorPlaneProject(Mark.At-Prev,Up);
	const double T = FMath::Clamp(FVector::DotProduct(Foot-Prev,PathXY)/FMath::Max(1.,PathXY.SizeSquared()),0.,1.);
	const FVector Check = Prev+(Mark.At-Prev)*T;
	const double FloorError = FMath::Abs(FVector::DotProduct(Foot-Check,Up));
	if (FloorError > WorstFloor) { WorstFloor = FloorError; WorstLeg = Leg; }
	Travel += FVector::VectorPlaneProject(Foot-Last,Up).Size();
	Last = Foot;
	const bool bRushing = Id == 166 && bStarted && !bOrdered;
	if (Id == 166 && bStarted)
	{
		if (Clock.State == EStep::Upper) { Gates |= 1; }
		if (Clock.State == EStep::Sprint) { Gates |= 2; }
		if (Clock.State == EStep::Finished) { Gates |= 4; }
	}
	const FVector Remaining = FVector::VectorPlaneProject(Mark.At-Foot, Up);
	const double Gap = Remaining.Size();
	const bool bLook = Mark.Hold > 0.;
	bArrived |= Mark.Action == EAction::Tea || Gap < (bLook ? 9. : bRushing ? 19. : 13.);
	FVector Target = View;
	if (!bArrived)
	{
		const FVector Direction = Remaining.GetSafeNormal();
		const double Slope = FVector::DotProduct(Mark.At-Prev,Up)/FMath::Max(1.,PathXY.Size());
		const bool bLong = Gap > 190.;
		Input.bWalk = Gap < 117. || (!bRushing && !bLong);
		Input.bRun = bRushing && Gap > 245. && FVector::DotProduct(Direction,Ahead)>.887
			&& FMath::Abs(Slope) < .18;
		const double Throttle = FMath::Clamp(Gap/(bLook ? 57. : 42.),.214,1.);
		Input.Forward = FVector::DotProduct(Direction,Ahead)*Throttle;
		Input.Right = FVector::DotProduct(Direction,Right)*Throttle;
		Target = (Direction+Up*(Slope*.649-.034)).GetSafeNormal();
	}
	if (bLook && (bArrived || Gap < 133.)) { Target = (Mark.Face-Eye).GetSafeNormal(); }
	if (bArrived && FVector::DotProduct(View,Target)>.995)
	{
		Dwell += Dt;
		if (!Mark.Photo.IsEmpty() && Dwell > Mark.Hold*.76 && PhotoLeg != Leg && !FScreenshotRequest::IsScreenshotRequested())
		{
			IFileManager::Get().MakeDirectory(*Directory,true);
			FScreenshotRequest::RequestScreenshot(Directory/Mark.Photo,false,false);
			PhotoLeg = Leg;
		}
		if (Dwell >= Mark.Hold)
		{
			const bool bSite = Walker.IsFocusingOn(City);
			switch (Mark.Action)
			{
			case EAction::Fare:
				if (bSite && Prompt.Contains(Id == 165 ? TEXT("to Neon Market") : TEXT("Night Express to Crown Quay")))
				{
					bTicket = true;
					Input.bUse = true;
				}
				break;
			case EAction::Card:
				if (bSite && Prompt.Contains(TEXT("Run the Saffron Steps")))
				{
					Balance = City->GetWorld()->GetAuthGameMode<ASpaceGameMode>()->Books().Credits();
					bStarted = true;
					Input.bUse = true;
					Next();
				}
				break;
			case EAction::Plate:
				if (bSite && Prompt.Contains(TEXT("Collect your spice tea")) && Clock.State == EStep::Finished)
				{
					for (const auto& Person : City->Folk())
					{
						auto* Candidate = Cast<ASpaceNpc>(Person.Get());
						if (IsValid(Candidate) && Candidate->Trade() == TEXT("bartender")
							&& FVector::DistSquared(Candidate->FloorPoint(),Post)<85.*85.)
						{
							Clerk = Candidate;
							break;
						}
					}
					if (ASpaceNpc::AreNpcsDisabled() || (Clerk.IsValid() && Clerk->CounterPose().Active))
					{
						bOrdered = true;
						Input.bUse = true;
						Next();
					}
				}
				break;
			case EAction::Balcony:
			{
				FString CheckNote;
				bBalcony = SpaceCounterVisit::Validate(*City,Walker,TEXT("bartender"),City->ToWorld({-350.08,735.696,20.52}),CheckNote);
				if (bBalcony) { Next(); }
				break;
			}
			default:
				Next();
				break;
			}
		}
	}
	const double Clamp = (bRushing ? 3.451 : 2.419)*Dt;
	auto Pitch = [this](const FVector& D) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(D,Up),-1.,1.)); };
	Input.YawRad = FMath::Clamp(FMath::Atan2(FVector::DotProduct(Target,Right), FVector::DotProduct(Target,Ahead)),-Clamp,Clamp);
	Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(View),-Clamp,Clamp);
	Walker.Script = Input;
}

bool FSpaceSaffronTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	using namespace SpaceSaffron;
	Walker.Script = ASpaceCharacter::FCommands();
	const auto* City = Station.Get();
	if (!City || !City->SaffronRun() || Path.IsEmpty()) { return false; }
	const FClock& Clock = City->SaffronRun()->Progress();
	const FVector Foot = SaffronTour::Feet(Walker,Up);
	const auto& Mark = Path[FMath::Min(Path.Num()-1,Leg)];
	const double Error = FVector::Dist(Foot,Mark.At);
	bool Ok = Finished() && !Walker.IsDown() && Error < 37. && WorstFloor < 33.;
	Note += FString::Printf(TEXT(", walked %.2fm, marks %d/%d, target %.1fcm height %.1fcm worst_waypoint=%d"),
		Travel*.01,Leg,Path.Num(),Error,WorstFloor,WorstLeg);
	if (Conversation(Id))
	{
		Ok &= SpaceCounterVisit::Validate(*City,Walker,Service(Id),Post,Note);
		if (Id == 167) { Ok &= bBalcony; Note += FString::Printf(TEXT(", balcony=%d"), bBalcony); }
	}
	else if (Id == 176)
	{
		int32 Walking = 0;
		double Longest = 0.;
		for (const auto& Visit : Strollers)
		{
			Longest = FMath::Max(Longest,Visit.MaxTravelCm);
			Walking += Visit.MaxTravelCm >= 155. ? 1 : 0;
		}
		Ok &= Strollers.Num() >= 4 && Walking > 0 && Travel > 1500.;
		Note += FString::Printf(TEXT(", seen=%d moving=%d longest=%.2fm"),Strollers.Num(),Walking,Longest*.01);
	}
	else if (Id == 166)
	{
		const auto* Game = City->GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		const bool Free = Game && Game->Books().Credits() == Balance;
		const bool Drink = Walker.Drink().Drink == SpaceRefreshment::EDrink::Spice && Walker.Drink().Remaining == 3;
		Ok &= bStarted && bOrdered && Gates == 7 && Clock.State == EStep::Collected && Clock.Elapsed > 0.
			&& Clock.Elapsed <= Limit && Free && Drink && Travel > 7100.;
		Note += FString::Printf(TEXT(", clock=%d stages=%x time=%.2f free=%d tea=%d server=%d"),
			int(Clock.State),Gates,Clock.Elapsed,Free,Drink,Clerk.IsValid());
	}
	else
	{
		Ok &= bTicket && GateError >= 0. && GateError < 55.;
		Note += FString::Printf(TEXT(", transfer=%.1fcm"),GateError);
		if (Id == 165) { Ok &= Walker.FocusPrompt().Contains(TEXT("Saffron Steps")); }
	}
	if (!Finished()) { Note += TEXT(", focused ") + Walker.FocusPrompt(); }
	Note += FString::Printf(TEXT(", %s=%d"),SaffronTour::Results[SaffronTour::Slot(Id)],Ok);
	return Ok;
}
