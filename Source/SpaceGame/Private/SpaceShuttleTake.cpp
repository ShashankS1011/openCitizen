#include "SpaceShuttleTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceShuttle.h"
#include "SpaceShuttleChart.h"
#include "SpaceShuttleSpeech.h"
#include "SpaceTalkRows.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace StarlingTake
{
	constexpr double Lane=-5.37;
	static FVector Feet(const ASpaceCharacter& By,FVector Up)
	{
		return By.GetActorLocation()-Up*By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	static FVector Position(const FTransform& Frame,FVector P)
	{
		return Frame.TransformPositionNoScale(FVector(P.X,-P.Y,P.Z)*100.);
	}
}

bool FSpaceShuttleTake::Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite*& Site,FVector& Start,FVector& Facing,FString& Note)
{
	using namespace StarlingTake;
	*this=FSpaceShuttleTake();
	Id=Scenario;
	auto* Line=Game.StarlingPost();
	if (!Line || !Line->InService()) { return false; }
	bNoCrew=ASpaceNpc::AreNpcsDisabled();
	From=Id>=211 && Id<=214 ? 1 : 0;
	Site=From ? Game.City.Get() : Game.Station.Get();
	if (!Site) { return false; }
	Initial=Game.Books().Credits();
	Ship=Game.PlayerShip();
	Dock=Game.DockedPlace();
	if (Ship.IsValid())
	{
		ShipAt=Ship->GetActorLocation();
		if (const auto* Pad=Ship->PadInReach()) { Bay=Pad->Name; }
	}
	Trips=Line->Status().Trips;
	Revision=Line->Letter().Revision;
	bReply=Id==211 && Line->Letter().At(From)==Starling::EAction::Reply;
	bTravel=Id==210 || Id==211;
	if (bTravel && !bReply && Line->Letter().At(From)!=Starling::EAction::Accept)
	{
		Note=TEXT("Expecting a fresh cover or a reply from the preceding flight");
		return false;
	}

	int32 Port=From;
	const auto View=[&](double X,double Y,FVector Look,double Wait,const TCHAR* Label=TEXT(""),EAct Act=EAct::Walk)
	{
		const FTransform Frame=Line->Room(Port);
		const FVector At=Position(Frame,{X,Y,.0});
		if (!Path.IsEmpty() && Path.Last().Port==Port) { Expected+=FVector::Dist(At,Path.Last().At); }
		Path.Add({At,Position(Frame,Look),Label,Wait,Act,Port});
	};
	const auto Via=[&](double X,double Y) { View(X,Y,FVector::ZeroVector,0.); };
	const auto Mark=[&](const TCHAR* Tag,EAct Act=EAct::Cover)
	{
		View(-3.62,-6.731,{-3.622,-7.79,1.488},1.156,Tag,Act);
	};
	const auto Counter=[&](const TCHAR* Tag,EAct Act)
	{
		View(3.456,-10.432,{5.526,-10.432,1.548},1.474,Tag,Act);
	};
	const auto Ticket=[&]()
	{
		View(-3.062,-23.744,{-3.062,-25.127,1.334},1.04,TEXT("ticket"),EAct::Ticket);
	};
	const auto Gate=[&]()
	{
		View(Lane,-16.17,{Lane,-25.34,3.586},1.654,TEXT("clock"));
		Via(Lane,-23.58);
	};
	const auto Cabin=[&](bool bCancel)
	{
		View(Lane,-27.537,{Lane,-35.55,1.38},1.538,TEXT("cabin"));
		Via(Lane,-32.663);
		if (bCancel)
		{
			Via(Lane+1.008,-34.347);
			View(Lane+1.047,-36.033,{Lane,-36.133,1.082},1.24,TEXT("aisle"),EAct::Cancel);
		}
		else
		{
			View(Lane,-35.104,{Lane,-35.552,1.082},1.088,TEXT("seat"),EAct::Board);
		}
	};
	const auto Outside=[&]()
	{
		// Follow the same clear shoulder of the seat as an arriving rider.
		if (!FParse::Param(FCommandLine::Get(),TEXT("PriorShuttleExit")))
		{
			Via(Lane+1.047,-34.347);
		}
		View(Lane,-35.104,{Lane,-28.191,1.676},1.07,TEXT("stand"));
		Via(Lane,-32.663); Via(Lane,-27.537);
		View(Lane,-23.58,{-2.44,-13.611,3.072},1.243,TEXT("arrivals"));
	};
	switch (Id)
	{
	case 208:
	case 212:
		if (From)
		{
			Note=TEXT("Lantern Express, astrolabe, postal desk and directions into town");
			View(-9.,6.561,{-6.187,8.437,1.667},1.451,TEXT("landing"));
			Via(-9.,7.823);
			View(-3.273,7.823,{.0,.0,3.477},1.462,TEXT("gate"));
			Via(-3.273,1.819); Via(.0,1.819);
		}
		else
		{
			Note=TEXT("Rim Transfer platform, luggage scanner, postal desk and fare");
			View(-8.956,12.144,{.0,11.842,1.733},1.548,TEXT("platform"));
			View(.0,11.842,{.0,.0,3.542},1.638,TEXT("gate"));
			Via(.0,1.831);
		}
		View(.0,-1.449,{-2.621,-11.181,2.713},1.34,TEXT("welcome"));
		View(.0,-6.731,{4.528,-10.432,2.406},1.002,TEXT("sort"));
		Via(.0,-10.432);
		if (bNoCrew) { Gate(); Ticket(); Via(Lane,-23.58); }
		else { Counter(TEXT("agent"),EAct::Fare); Via(.0,-10.432); }
		View(Lane,-16.17,{Lane,-25.34,3.309},2.381);
		break;
	case 209:
	case 214:
		Note=From ? TEXT("The Meridian paper loft and a walk down the observation gallery")
			: TEXT("A letterpress on Highport, counter service and the observation gallery");
		View(.0,-6.731,{-3.622,-7.881,1.598},1.341,TEXT("frame"));
		Mark(TEXT("cover"));
		Via(-3.62,-5.336); Via(-6.049,-5.336);
		View(-7.771,-7.626,{-14.511,-6.611,1.827},1.565,TEXT("shop"));
		View(-12.877,-7.626,{-12.877,-5.298,1.529},1.355,TEXT("printer"),bNoCrew ? EAct::Walk : EAct::Printer);
		Via(-12.877,-8.41);
		View(-12.877,-12.663,{-16.141,-5.961,2.214},1.63,TEXT("machines"));
		Via(-14.116,-14.886);
		View(-14.56,-17.862,{-18.316,-20.662,1.316},1.374,TEXT("gallery"));
		View(-13.099,-21.052,{-8.174,-33.416,1.733},2.04);
		break;
	case 210:
	case 211:
		Note=From ? TEXT("Meridian to Highport, with the reply") : TEXT("Highport to Meridian, with the flight cover");
		View(.0,-6.731,{3.911,-10.432,1.934},1.162,TEXT("office"));
		if (bNoCrew)
		{
			Mark(TEXT("issue"),EAct::Carry); Via(.0,-6.731); Via(.0,-10.432);
		}
		else
		{
			Via(.0,-10.432); Counter(TEXT("issue"),EAct::Carry); Via(.0,-10.432);
		}
		Gate();
		Cabin(false);
		Port=1-Port;
		Outside();
		Via(Lane,-16.17); Via(.0,-10.432);
		if (!bNoCrew) { Counter(TEXT("deliver"),EAct::Send); Via(.0,-10.432); }
		Via(.0,-6.731);
		Mark(TEXT("crossing"),bNoCrew ? EAct::Send : EAct::Cover);
		View(-3.62,-6.731,{-3.622,-7.79,1.514},1.913);
		break;
	case 213:
		Note=TEXT("Side access to seat 01, voluntary cancellation and free return information");
		View(Lane,-23.58,{Lane,-29.737,1.418},1.496,TEXT("threshold"));
		Cabin(true); Outside(); Ticket(); Via(Lane,-23.58);
		View(Lane,-16.17,{2.822,-18.882,1.942},1.866);
		break;
	case 215:
		Note=TEXT("From Rim berth through the new transfer bay to the Skylark");
		View(17.246,11.842,{10.061,11.842,1.991},1.456,TEXT("berth"));
		Via(11.838,11.842); Via(.0,11.842); Via(.0,1.831);
		View(.0,-1.449,{-4.577,-17.978,3.081},1.541,TEXT("exit"));
		Via(.0,-6.731); Via(.0,-10.432);
		Gate(); Ticket(); Via(Lane,-23.58);
		View(Lane,-27.537,{Lane,-35.699,1.392},2.242);
		break;
	default: return false;
	}
	Start=Last=Path[0].At;
	Facing=FVector::VectorPlaneProject(Path[0].Face-Start,Site->GetActorUpVector()).GetSafeNormal();
	return true;
}

void FSpaceShuttleTake::Next()
{
	++Leg;
	bArrived=bUse=false;
	Speaking=Dwell=Elapsed=0.;
	Clerk.Reset();
	Choice=0;
}

void FSpaceShuttleTake::Photo(const FString& Directory,const FString& Label,bool bUI)
{
	if (Label.IsEmpty() || Photos.Contains(Label) || FScreenshotRequest::IsScreenshotRequested()) { return; }
	IFileManager::Get().MakeDirectory(*Directory,true);
	FScreenshotRequest::RequestScreenshot(Directory / FString::Printf(TEXT("starling_%d_%s.png"),Id,*Label),bUI,false);
	Photos.Add(Label);
}

void FSpaceShuttleTake::Visit(ASpaceGameMode& Game,FSpaceShuttle& Line,const FString& Directory,double Dt)
{
	using namespace SpaceShuttleSpeech;

	const FMark& Mark=Path[Leg];
	const auto Action=Mark.Act;
	auto& Menu=Game.Menu();
	Dwell+=Dt;
	Speaking+=Dt;
	if (Dwell>6.8 || Speaking>18.5) { Error=FString::Printf(TEXT("menu stalled on leg %d, choice %d"),Leg,Choice); return; }
	if (!Menu.IsOpen()) { return; }
	const bool bPaper=Action==EAct::Ticket || Action==EAct::Cover || bNoCrew;
	const bool bNorth=Mark.Port==0;
	const bool bPost=Action==EAct::Carry || Action==EAct::Send;
	if (!bPaper && (!Clerk.IsValid() || !Clerk->InDialogue() || Menu.Page().SpokenLine.IsEmpty())) { return; }
	if (!bPaper && Choice==0 && !Game.Dialogue.Greeting.IsEmpty())
	{
		// Give a guide presenting the clerk time to finish. Speaking still
		// times out if the guide or the ordinary conversation cannot advance.
		Dwell=0.;
		return;
	}
	if (bPaper && Menu.Page().Title!=TEXT("STARLING POST")) { Error=TEXT("wrong notice"); return; }
	if (Choice==0 && Dwell>1.2)
	{
		const TCHAR* Row=TEXT("");
		const TCHAR* Say=TEXT("");
		const bool Read=Action==EAct::Ticket || Action==EAct::Cover || (Action==EAct::Carry && bReply && bNoCrew);
		if (Action==EAct::Ticket) { Row=TEXT("Returning to your ship"); }
		else if (Read) { Row=TEXT("First flight cover"); }
		else if (Action==EAct::Fare)
		{
			Row=bNorth ? TEXT("What's the fare?") : TEXT("How do I get into town?");
			Say=bNorth ? Passage : Pier;
		}
		else if (Action==EAct::Printer)
		{
			Row=bNorth ? TEXT("How does the press work?") : TEXT("You make the paper here?");
			Say=bNorth ? Cylinder : Papers;
		}
		else if (Action==EAct::Carry && !bReply)
		{
			Row=TEXT("I can carry the first flight cover.");
			Say=bNorth ? AcceptAbove : AcceptBelow;
		}
		else if (Action==EAct::Carry && bReply)
		{
			Row=TEXT("Where do I take this envelope?");
			Say=TakeUp;
		}
		else if (Action==EAct::Send && !bReply)
		{
			Row=TEXT("Here's the envelope from your cousin.");
			Say=bNorth ? HandAbove : HandBelow;
		}
		else if (Action==EAct::Send && bReply)
		{
			Row=TEXT("Both marks. Ready for the frame?");
			Say=bNorth ? BackAbove : BackBelow;
		}
		if (!Menu.Find(Row)) { Error=FString::Printf(TEXT("missing option '%s'"),Row); return; }
		if (Read)
		{
			const auto& Detail=Menu.Page().Rows[Menu.Cursor()].Detail;
			if (!Detail.IsSet() || Detail.Body.IsEmpty()) { Error=TEXT("empty printed information"); return; }
		}
		else
		{
			const auto Before=Line.Letter().Revision;
			Menu.Pick();
			if (!bNoCrew && Menu.Page().SpokenLine!=Say) { Error=TEXT("wrong spoken reply"); return; }
			if (bPost && !(Action==EAct::Carry && bReply))
			{
				if (Line.Letter().Revision!=Before+1) { Error=TEXT("letter unchanged"); return; }
				++Letters;
			}
		}
		if (Action==EAct::Carry && (!Line.Letter().Pending() || Line.Letter().Brought
			|| Line.Letter().Destination()==From || Line.Stamps(From)<1))
		{
			Error=TEXT("cover not ready to board"); return;
		}
		if (!bPaper) { ++Clerks; }
		if (Action==EAct::Ticket) { ++Tickets; }
		if (Action==EAct::Cover) { ++Cases; }
		++Choice;
		Dwell=0.;
	}
	if (Choice>0)
	{
		if (Dwell>.69) { Photo(Directory,Mark.Photo+TEXT("_card"),true); }
		if (Dwell<(bPaper ? 1.443 : 3.276)) { return; }
		if (bPaper) { Menu.Back(); }
		else if (Menu.Find(SpaceTalkRows::Leave)) { Menu.Pick(); }
		else { Error=TEXT("no way out of dialogue"); return; }
		if (Menu.IsOpen()) { Error=TEXT("menu remained open"); return; }
		Next();
	}
}

void FSpaceShuttleTake::Ride(ASpaceGameMode& Game,FSpaceShuttle& Line,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	using namespace StarlingTake;
	using namespace Starling;

	ASpaceCharacter::FCommands Input;
	const auto& Run=Line.Status();
	const bool AboardNow=Walker.IsInSmartObjectSlot() && FSpaceShuttle::Owns(Walker.ActiveSmartObjectClaim());
	const bool Cancel=Path[Leg].Act==EAct::Cancel;
	const auto Cabin=Line.Vessel();
	const auto Up=Cabin.GetUnitAxis(EAxis::Z);
	Aboard+=Dt;

	if (bExit && !AboardNow)
	{
		if (!Run.Waiting() || !bSeated || Run.Port!=(Cancel ? From : 1-From)) { Error=TEXT("exit at the wrong gate"); return; }
		Last=Feet(Walker,Up);
		const FVector ExpectedExit=FParse::Param(FCommandLine::Get(),TEXT("PriorShuttleExit"))
			? FVector(.0,829.2,.0) : FVector(104.7,922.1,.0);
		ExitGap=FVector::Dist(Last,Cabin.TransformPositionNoScale(ExpectedExit));
		Photo(Directory,TEXT("aisle_exit"));
		Next();
		return;
	}
	const bool Chart=Game.Menu().IsOpen() && (bChartAsk || bFinalRead) && Run.Travelling()
		&& Game.Menu().Page().Title==TEXT("SKYLARK    /    SEAT 01");
	if (!AboardNow || (Game.Menu().IsOpen() && !Chart) || Aboard>(Cancel ? 3. : 97.))
	{
		Error=TEXT("cabin did not hold the seat");
		return;
	}
	bSeated=true;
	if (Walker.HasVisibleBackKit()) { ++Failures; }
	// Capture the view before the use input. A photo requested alongside
	// bUse sees the first frame outside, after the claim is released.
	if (Run.Stage==ERun::Seating && Aboard>.59 && Aboard<.894 && !bExit)
	{
		if (!Photos.Contains(TEXT("seated")))
		{
			const auto Eye=Cabin.InverseTransformPositionNoScale(Walker.InteractionHeadCm());
			const auto Direction=Cabin.InverseTransformVectorNoScale(Walker.LookDirection());
			UE_LOG(LogTemp,Display,TEXT("[starling-seat] id=%d after=%.3f at=%s aim=%s"),
				Id,Aboard,*Eye.ToCompactString(),*Direction.ToCompactString());
		}
		Photo(Directory,TEXT("seated"));
	}
	if (Run.Stage==ERun::Seating && Cancel && Aboard>.929 && !bExit)
	{
		Input.bUse=bExit=true;
		Photo(Directory,TEXT("cancel"));
	}
	if (Run.Locked() && Cancel) { Error=TEXT("too late to cancel"); return; }
	if (Run.Travelling())
	{
		if (!Line.Sealed() || !Run.Locked() || FSpaceShuttle::CanStand(Walker) || Walker.GetCharacterMovement()->IsFalling())
		{
			++Failures;
		}
		const FVector Aim=Cabin.InverseTransformVectorNoScale(Walker.LookDirection()).GetSafeNormal();
		const FVector Here=Feet(Walker,Up);
		const FVector At=Cabin.InverseTransformPositionNoScale(Here);
		const FVector Head=Cabin.InverseTransformPositionNoScale(Walker.InteractionHeadCm());
		const double T=Run.Time;
		if (AirFrames)
		{
			FlightM+=FVector::Dist(Here,Last)*.01;
			GazeChange=FMath::Max(GazeChange,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Aim.Dot(PreviousAim),-1.,1.))));
		}
		bool bDeck=false;
		const FVector Gravity=Walker.WalkUpAt(Here,&bDeck);
		if (!bDeck || Gravity.Dot(Up)<.9999 || Walker.GetActorUpVector().Dot(Up)<.9999) { ++Failures; }
		WorstFloor=FMath::Max(WorstFloor,FMath::Abs(At.Z));
		Slip=FMath::Max(Slip,(At-FVector(0.,932.1,0.)).Size());
		SightLow=FMath::Min(SightLow,Head.Z);
		SightHigh=FMath::Max(SightHigh,Head.Z);
		Gaze=FMath::Max(Gaze,std::abs(Aim.X));
		Last=Here;
		PreviousAim=Aim;
		++AirFrames;
		AirTime+=Dt;
		Furthest=FMath::Max(Furthest,FVector::Distance(Here,Line.Room(From).GetLocation())*.01);
		if (T>11. && !bDoor)
		{
			const auto* Frame=Walker.ActiveSmartObjectClaim().MovingSeatFrame.Get();
			FCollisionQueryParams Filter(TEXT("SkylarkGateQA"),true,&Walker);
			FHitResult Hit;
			if (Frame && Walker.GetWorld()->LineTraceSingleByChannel(Hit,
				Cabin.TransformPositionNoScale(FVector(70.,51.,45.)),
				Cabin.TransformPositionNoScale(FVector(70.,-31.,45.)),ECC_Pawn,Filter)
				&& Hit.GetActor()==Frame->GetOwner())
			{
				bDoor=true;
			}
			if (!bDoor && T>12.) { Error=TEXT("no physical door behind the cabin"); return; }
		}
		// A passenger can look out of the side window and return to the
		// same view while the craft rolls. Try both possible exit inputs.
		if (T>13.1 && T<19.7)
		{
			Input.YawRad=FMath::Clamp(.62-FMath::Atan2(-Aim.X,Aim.Y),-.81*Dt,.81*Dt);
			if (Aim.X<-.506) { bView=true; }
		}
		else if (T>=19.7 && T<24.) { Input.YawRad=FMath::Clamp(-FMath::Atan2(-Aim.X,Aim.Y),-.839*Dt,.839*Dt); }
		// Read one of the two brass instruments, leave the card with
		// normal menu input and recover the original view before entry.
		const bool VisitChart=T>29.37 && T<38.48;
		const bool LateRead=Id==211 && T>82.34;
		if (VisitChart || LateRead)
		{
			const auto Point=Starling::Dial(From ? 1 : -1);
			const auto Toward=(FVector(Point.X,Point.Y,Point.Z)*100.-Head).GetSafeNormal();
			const bool ReturnView=bCardExit && !LateRead;
			const double Yaw=ReturnView ? .0 : FMath::Atan2(-Toward.X,Toward.Y);
			const double Pitch=ReturnView ? .0 : FMath::Asin(Toward.Z);
			const bool NeedRead=LateRead ? !bFinalRead : !bChartAsk;
			if (NeedRead || ReturnView)
			{
				Input.YawRad=FMath::Clamp(Yaw-FMath::Atan2(-Aim.X,Aim.Y),-1.061*Dt,1.061*Dt);
				Input.PitchRad=FMath::Clamp(Pitch-FMath::Asin(Aim.Z),-.83*Dt,.83*Dt);
			}
			if (NeedRead && Toward.Dot(Aim)>.999 && Walker.FocusPrompt()==TEXT("Read the Skylark flight card"))
			{
				Input.bUse=true;
				if (LateRead) { bFinalRead=true; }
				else { bChartAsk=true; }
			}
			if (Chart && VisitChart)
			{
				ReadingFor+=Dt;
				if (!Game.Menu().Page().Art) { Error=TEXT("missing illustrated route"); return; }
				if (ReadingFor>.61) { Photo(Directory,TEXT("route"),true); }
				if (ReadingFor>1.26 && !bChartSeen)
				{
					auto& Menu=Game.Menu();
					if (!Menu.Find(TEXT("Returning to your ship")) || Menu.Page().Rows[Menu.Cursor()].Detail.Body.IsEmpty())
					{
						Error=TEXT("missing ship position"); return;
					}
					bChartSeen=true;
				}
				if (ReadingFor>1.821) { Photo(Directory,TEXT("ship"),true); }
				if (ReadingFor>2.47)
				{
					Game.Menu().Back();
					bCardExit=!Game.Menu().IsOpen();
				}
			}
			if (Chart && LateRead) { bFinalDismiss=true; }
		}
		if (!VisitChart && T>25. && T<78. && (std::abs(Aim.X)>.055 || std::abs(Aim.Z)>.055)) { ++Failures; }
		if (T>23.4 && !bTried) { Input.bUse=bTried=true; }
		if (T>52.8 && Held==0) { Input.bJump=true; Input.Forward=1.; ++Held; }
		if (Line.ShieldAngle()>70.) { ++Saw; }
		if (T>5.9) { Photo(Directory,TEXT("release")); }
		if (T>17.4) { Photo(Directory,TEXT("bank")); }
		if (T>28.32) { Photo(Directory,TEXT("horizon")); }
		if (T>41.228) { Photo(Directory,TEXT("shield")); }
		if (T>55.45) { Photo(Directory,TEXT("surface")); }
		if (T>74.26) { Photo(Directory,TEXT("approach")); }
		if (T>82.21) { Photo(Directory,TEXT("settle")); }
	}
	else if (Run.Waiting() && !Cancel && !bExit)
	{
		if (!Line.Letter().Brought || Run.Port==From || !FSpaceShuttle::CanStand(Walker)
			|| Run.Trips!=Trips+1 || Run.Gate<.9999)
		{
			Error=TEXT("arrival before gate opened or missing cover"); return;
		}
		Input.bUse=bExit=true;
	}
	Walker.Script=Input;
}

void FSpaceShuttleTake::Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	using namespace StarlingTake;
	ASpaceCharacter::FCommands Input;
	Walker.Script=Input;
	if (Finished() || !Path.IsValidIndex(Leg)) { return; }
	auto* Line=Game.StarlingPost();
	if (!Line || !Line->InService() || Walker.IsDown()) { Error=TEXT("service lost"); return; }
	if (bTravel)
	{
		const auto* Parked=Ship.Get();
		const auto* Current=Parked ? Parked->PadInReach() : nullptr;
		if (Parked)
		{
			VesselDrift=FMath::Max(VesselDrift,FVector::Distance(Parked->GetActorLocation(),ShipAt));
		}
		if (!Current || Current->Name!=Bay || Parked!=Game.PlayerShip() || !Parked->IsLanded()
			|| Parked->HasPilot() || Current->Place!=Dock)
		{
			++Unmoored;
		}
	}
	const auto& Mark=Path[Leg];
	const auto Action=Mark.Act;
	Clock+=Dt;
	Elapsed+=Dt;
	const bool Boarding=Action==EAct::Board || Action==EAct::Cancel;
	if (Boarding && bUse) { Ride(Game,*Line,Walker,Directory,Dt); return; }
	const auto* Site=Mark.Port ? Game.City.Get() : Game.Station.Get();
	if (!Site || Site->IsHidden() || Walker.IsInSmartObjectSlot()) { Error=TEXT("public deck not active"); return; }
	const FTransform Frame=Line->Room(Mark.Port);
	const FVector Up=Frame.GetUnitAxis(EAxis::Z);
	const FVector Foot=Feet(Walker,Up);
	const FVector Delta=FVector::VectorPlaneProject(Mark.At-Foot,Up);
	const double Gap=Delta.Size();
	const double Z=std::abs(Up.Dot(Mark.At-Foot));
	if (Z>64.) { Error=TEXT("walk fell off the deck"); return; }
	WorstFloor=FMath::Max(WorstFloor,Z);
	const FVector Step=Foot-Last;
	const double Stride=FVector::VectorPlaneProject(Step,Up).Size();
	WorstRise=FMath::Max(WorstRise,std::abs(Up.Dot(Step)));
	WorstStride=FMath::Max(WorstStride,Stride);
	if (Step.Size()>WorstStep)
	{
		WorstStep=Step.Size();
		StepSeconds=Dt;
		StepLeg=Leg;
	}
	Travel+=Stride;
	Last=Foot;
	if (bUse) { Visit(Game,*Line,Directory,Dt); return; }
	if (Game.Menu().IsOpen()) { Error=TEXT("unexpected menu"); return; }
	const double Range=Leg && Path[Leg-1].Port==Mark.Port ? FVector::Dist(Path[Leg-1].At,Mark.At) : 0.;
	if (Elapsed>8.+Mark.Hold+Range/99.)
	{
		Error=FString::Printf(TEXT("blocked %d, %.0f cm short at %s"),Leg,Gap,*Frame.InverseTransformPositionNoScale(Foot).ToCompactString());
		return;
	}

	const FVector GazeNow=Walker.LookDirection().GetSafeNormal();
	const FVector Along=FVector::VectorPlaneProject(GazeNow,Up).GetSafeNormal();
	const FVector Right=Up.Cross(Along);
	const bool Staff=!bNoCrew && (Action==EAct::Fare || Action==EAct::Carry || Action==EAct::Send || Action==EAct::Printer);
	if (Staff && !Clerk.IsValid())
	{
		for (AActor* Person : Site->Folk())
		{
			auto* Local=Cast<ASpaceNpc>(Person);
			if (!IsValid(Local)) { continue; }
			if (Action==EAct::Printer
				? (Local->Trade()==TEXT("merchant") &&
					FVector::DistSquared(Local->WorkPost(),Position(Frame,{-12.877,-5.298,.0}))<FMath::Square(66.))
				: Line->IsClerk(*Local,Mark.Port))
			{
				Clerk=Local;
				break;
			}
		}
	}

	const bool Pause=Mark.Hold>0.;
	bArrived |= Gap<(Pause ? 6.1 : 10.4);
	FVector Target=GazeNow;
	if (!bArrived)
	{
		const FVector D=Delta.GetSafeNormal();
		const double Speed=FMath::Clamp(Gap/(Pause ? 57. : 38.),.217,1.);
		Input.Forward=D.Dot(Along)*Speed;
		Input.Right=D.Dot(Right)*Speed;
		Input.bWalk=true;
		Target=(D-Up*.078).GetSafeNormal();
	}
	if (Pause && (bArrived || Gap<122.))
	{
		const FVector Sight=Staff && Clerk.IsValid() ? Clerk->TalkPoint() : Mark.Face;
		Target=(Sight-Walker.InteractionHeadCm()).GetSafeNormal();
	}
	const double Limit=2.681*Dt;
	auto Pitch=[&](FVector V) { return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.)); };
	Input.YawRad=FMath::Clamp(FMath::Atan2(Target.Dot(Right),Target.Dot(Along)),-Limit,Limit);
	Input.PitchRad=FMath::Clamp(Pitch(Target)-Pitch(GazeNow),-Limit,Limit);
	if (bArrived && !Pause) { Next(); }
	else if (bArrived && Target.Dot(GazeNow)>.996)
	{
		Dwell+=Dt;
		if (Dwell>Mark.Hold*.7) { Photo(Directory,Mark.Photo); }
		if (Dwell>Mark.Hold)
		{
			FString Prompt;
			if (Action==EAct::Walk) { Next(); }
			else if (Staff ? (Clerk.IsValid() && Walker.IsFocusingOn(Clerk.Get()) && Clerk->HasAppearance())
				: (Walker.IsFocusingOn(Site) && Line->Focus(Walker,Prompt)==Site && Prompt==Walker.FocusPrompt()))
			{
				Input.bUse=bUse=true;
				Dwell=0.;
			}
		}
	}
	Walker.Script=Input;
}

bool FSpaceShuttleTake::Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const
{
	using namespace StarlingTake;
	Walker.Script=ASpaceCharacter::FCommands();
	const auto* Line=Game.StarlingPost();
	if (!Line || !Line->InService() || Path.IsEmpty()) { return false; }
	const auto& Stop=Path.Last();
	const auto Up=Line->Room(Stop.Port).GetUnitAxis(EAxis::Z);
	const double LastGap=(Stop.At-Feet(Walker,Up)).Size();
	const double View=Walker.LookDirection().Dot((Stop.Face-Walker.InteractionHeadCm()).GetSafeNormal());
	const auto& Run=Line->Status();
	const auto& Mail=Line->Letter();
	const auto Diff=static_cast<int64>(Game.Books().Credits())-Initial;
	const bool Parked=Ship.Get()==Game.PlayerShip() && Game.DockedPlace()==Dock;
	const bool Arrive=Id==208 || Id==212;
	const bool Print=Id==209 || Id==214;
	const bool Cancel=Id==213;
	const bool Fare=Id==215 || Cancel || (bNoCrew && Arrive);
	const bool Crew=Clerks==(bNoCrew ? 0 : bTravel ? 2 : (Print || Arrive) ? 1 : 0);
	const bool Reached=Leg==Path.Num() && Error.IsEmpty() && !Walker.IsInSmartObjectSlot() && LastGap<24. && View>.968
		&& !Walker.GetCharacterMovement()->IsFalling() && WorstFloor<19. && WorstRise<19. && WorstStep<126. && Travel>Expected*.897 && Travel<Expected*1.198
		&& !Game.Menu().IsOpen() && !Walker.IsDown() && Run.Waiting() && Run.Port==Stop.Port && Run.OpenAt(Stop.Port)>.999;
	bool OK=Reached && Crew && Parked && Diff==0 && Tickets==int32(Fare)
		&& Cases==int32(Print || (bTravel && !bNoCrew)) && Failures==0 && Run.Trips==Trips+int32(bTravel);
	if (bTravel)
	{
		const double Separation=FVector::Distance(Line->Room(0).GetLocation(),Line->Room(1).GetLocation())*.01;
		OK &= !Bay.IsEmpty() && Dock!=INDEX_NONE && Unmoored==0 && VesselDrift<28.;
		Note+=FString::Printf(TEXT(", berth=%s vessel_drift_cm=%.2f unmoored=%d"),*Bay,VesselDrift,Unmoored);
		OK &= bSeated && bExit && bView && bTried && bDoor && Held==1 && Saw>5 && AirFrames>277 && Slip<8.
			&& bChartAsk && bChartSeen && bCardExit && (Id!=211 || (bFinalRead && bFinalDismiss))
			&& Gaze>.5 && GazeChange<12. && SightLow>105. && SightHigh<151. && ExitGap<19.
			&& AirTime>Starling::Duration-.67 && AirTime<Starling::Duration+.67 && Furthest>Separation*.988
			&& FlightM>Separation*.988 && FlightM<Separation*1.451
			&& Letters==(bReply ? 1 : 2) && Mail.Revision==Revision+Letters+1
			&& Line->Stamps(Stop.Port)==2 && Line->Stamps(From)==(bReply ? 2 : 1)
			&& (bReply ? Mail.Done() : Mail.At(Stop.Port)==Starling::EAction::Reply);
	}
	else
	{
		OK &= Mail.Revision==Revision && (!Cancel || (bSeated && bExit && ExitGap<19. && !AirFrames));
	}
	const TCHAR* const Probe[]={TEXT("rim"),TEXT("letterpress"),TEXT("to_meridian"),TEXT("to_highport"),
		TEXT("lantern"),TEXT("cancel"),TEXT("papermill"),TEXT("gate_three")};
	Note+=FString::Printf(TEXT(", %s=%d walked=%d/%d %.1fm gap=%.1f look=%.3f height=%.1f step=%.1f clerk=%d self=%d card=%d timetable=%d letters=%d park=%d net=%lld secs=%.1f prompt=%s %s"),
		Probe[Id-208],OK,Leg,Path.Num(),Travel*.01,LastGap,View,WorstFloor,WorstStep,Clerks,bNoCrew,Cases,Tickets,
		Letters,Parked,static_cast<long long>(Diff),Clock,*Walker.FocusPrompt(),*Error);
	Note+=FString::Printf(TEXT(", rise=%.1f stride=%.1f step_leg=%d dt=%.3f"),WorstRise,WorstStride,StepLeg,StepSeconds);
	if (bTravel || Cancel)
	{
		Note+=FString::Printf(TEXT(", chart=%d/%d/%d close_at_gate=%d/%d"),bChartAsk,bChartSeen,bCardExit,bFinalRead,bFinalDismiss);
		Note+=FString::Printf(TEXT(", flight=%d->%d trips=%u %.3fkm %.2fs air=%.2f seat=%.2f door=%d hand=%d shield=%d unsafe=%d gaze=%.3f change=%.2f eye=%.1f..%.1f exit=%.2f stamps=%d+%d done=%d"),
			From,Run.Port,Run.Trips-Trips,FlightM*.001,Aboard,AirTime,Slip,bDoor,Held,Saw,Failures,Gaze,GazeChange,
			SightLow,SightHigh,ExitGap,Line->Stamps(0),Line->Stamps(1),Mail.Done());
	}
	if (!OK && Game.Menu().IsOpen()) { Game.Menu().Close(); }
	return OK;
}
