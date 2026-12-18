#include "SpaceAvenueTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceFaceAnimInstance.h"
#include "SpaceMetaHuman.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceSite.h"
#include "SpaceStairTreads.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceStreetLife.h"
#include "SpaceStreetLifeSpeech.h"
#include "SpaceTalkRows.h"
#include "UnrealClient.h"

namespace StreetTake
{
	static bool TraceClerk()
	{
		static const bool bTrace=FParse::Param(FCommandLine::Get(),TEXT("TraceClerkFace"));
		return bTrace;
	}

	// Report both live controls and evaluated bones. These are distances
	// between named pivots in mm, not surface distances or penetrations.
	static void FaceSample(int32 Id,int32 Phase,double Time,double Dwell,ASpaceNpc* Person)
	{
		const auto* Face=Person ? SpaceMetaHuman::FindFaceComponent(Person) : nullptr;
		const auto* Rig=Face ? Cast<USpaceFaceAnimInstance>(Face->GetAnimInstance()) : nullptr;
		const auto* Mesh=Person ? Person->BodyMesh() : nullptr;
		const auto* Body=Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
		if (!Rig || !Body || !Face->GetSkeletalMeshAsset()) { return; }
		const auto Separation=[Face](FName A,FName B)
		{
			return Face->GetBoneIndex(A)!=INDEX_NONE && Face->GetBoneIndex(B)!=INDEX_NONE
				? 10.*FVector::Distance(Face->GetSocketLocation(A),Face->GetSocketLocation(B)) : -1.;
		};
		static const FName Upper(TEXT("FACIAL_C_LipUpper")),Lower(TEXT("FACIAL_C_LipLower"));
		static const FName Top(TEXT("FACIAL_C_TeethUpper")),Bottom(TEXT("FACIAL_C_TeethLower")),Tip(TEXT("FACIAL_C_Tongue4"));
		UE_LOG(LogTemp,Display,TEXT("[clerk-face] #%d actor=%u phase=%d t=%.4f dwell=%.4f local=%d active=%d voiced=%d voice_time=%.4f ")
			TEXT("direct=%d speaking=%d detail=%d amp=%.4f press=%.4f dental=%.4f tip=%.4f jaw=%.4f air=%.4f ")
			TEXT("lips=%.3f teeth=%.3f tongue=%.3f focused=%d solved=%d blink=%.4f lod=%d"),
			Id,Person->GetUniqueID(),Phase,Time,Dwell,Person->InDialogue(),Person->FinishingReply(),Person->CanRepeatReply(),Body->Bridge.ReplyTime,
			Rig->bUseDialogueShapes,Rig->bIsSpeaking,Rig->DialogueForm.Timed,Rig->DialogueArticulation.X,Rig->DialogueArticulation.Z,
			Rig->DialogueForm.Dental,Rig->DialogueForm.Tip,Rig->BpJawOpenAlpha,Rig->Breath.Jaw,
			Separation(Upper,Lower),Separation(Top,Bottom),Separation(Bottom,Tip),
			Rig->bFocused,Rig->bCurrentHeadSolved,Rig->BpBlinkAlpha,Face->GetPredictedLODLevel());
	}

	static FVector Feet(const ASpaceCharacter& Walker,FVector Up)
	{
		return Walker.GetActorLocation()-Up*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	static FVector Vector(SpaceStreetFlow::FAt A) { return {A.X,A.Y,A.Z}; }
	static SpaceStreetFlow::FAt Point(FVector P) { return {P.X,P.Y,P.Z}; }
	static void Look(ASpaceCharacter::FCommands& Input,const FVector& Up,const FVector& View,const FVector& Aim,double Limit)
	{
		const auto Ahead=FVector::VectorPlaneProject(View,Up).GetSafeNormal();
		const auto Right=Up.Cross(Ahead);
		auto Pitch=[&](const FVector& V){ return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.)); };
		Input.YawRad=FMath::Clamp(FMath::Atan2(Aim.Dot(Right),Aim.Dot(Ahead)),-Limit,Limit);
		Input.PitchRad=FMath::Clamp(Pitch(Aim)-Pitch(View),-Limit,Limit);
	}
}

bool FSpaceAvenueTake::Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note)
{
	*this=FSpaceAvenueTake();
	static const TCHAR* const Titles[]={
		TEXT("Archive Way, two pedestrian requests across moving traffic"),
		TEXT("Wait for a gap, stop an approaching van, step clear"),
		TEXT("The two flights up to the Folio desk"),
		TEXT("A fresh sheet from the Folio van to the working press"),
		TEXT("The public stacks, take a seat at the study table"),
		TEXT("The narrow crossing at the Courts"),
		TEXT("Across the tea garden to the buyer at Third Bell"),
		TEXT("Bitter orange, rain and a second opinion"),
		TEXT("From Saffron Market to the east tea gate"),
		TEXT("The patio, a last harvest and the third tin"),
		TEXT("Street boxes to a staffed public counter"),
		TEXT("Address mismatch and the run to the street"),
		TEXT("The visiting card, the reply and the brother in orbit"),
		TEXT("Hand the envelope to a waiting Civic Mail van"),
		TEXT("News on Archive Way"),
		TEXT("Return to the archivist and find the same edition upstairs")};
	static_assert(UE_ARRAY_COUNT(Titles)==16);
	Id=Scenario;
	const auto* Life=Site.StreetLife();
	if (!IsScenario(Id) || !Life || !Life->bReady || Life->Vans.Num()!=38 || Life->Posts.Num()!=8)
	{
		Note=TEXT("Meridian NEXT needs the streets, their traffic and collision kit for this route");
		return false;
	}
	Note=Titles[Id-292];
	Up=Site.GetActorUpVector();
	Town=&Site;
	bCrew=!ASpaceNpc::AreNpcsDisabled();
	Credits=Game.Books().Credits();
	StartingBook=Game.StreetBook.Save();
	ReleaseStart=Life->Releases;
	HoldStart=Life->Holds;
	StreetWalk::Each(Id,bCrew,Game.StreetBook.Has(FSpaceStreetBook::EMemory::Edition),Life->Stop,
		[&](SpaceStreetFlow::FAt A,SpaceStreetFlow::FAt D,const char* File,double Time,EAct Act,int Code)
	{
		const FVector Floor=Site.ToWorld(StreetTake::Vector(A));
		if (!Route.IsEmpty())
		{
			Expected+=FVector::VectorPlaneProject(Floor-Route.Last().Floor,Up).Size();
		}
		Route.Add({Floor,Site.ToWorld(StreetTake::Vector(D)),UTF8_TO_TCHAR(File),Time,Act,Code});
	});
	if (Route.Num()<2) { return false; }
	Feet=Last=Route[0].Floor;
	Heading=FVector::VectorPlaneProject(Route[0].Look-Feet,Up).GetSafeNormal();
	Site.UpdateCityInteriorStreaming(Feet);
	return true;
}

void FSpaceAvenueTake::Photo(const FString& Directory,const FString& Tag,bool UI)
{
	if (Tag.IsEmpty() || Photos.Contains(Tag) || FScreenshotRequest::IsScreenshotRequested()) { return; }
	IFileManager::Get().MakeDirectory(*Directory,true);
	FScreenshotRequest::RequestScreenshot(Directory / FString::Printf(TEXT("streets_%d_%s.png"),Id,*Tag),UI,false);
	Photos.Add(Tag);
}

void FSpaceAvenueTake::Next()
{
	++Leg;
	Dwell=Approach=Waiting=Spent=.0;
	Phase=0;
	bArrived=bUse=false;
	Attendant.Reset();
}

void FSpaceAvenueTake::Observe(const FSpaceStreetLife& Life,const ASpaceCharacter& Walker,const FVector& Foot,double Dt)
{
	using namespace SpaceStreetFlow;
	const auto& Mark=Route[Leg];
	const auto At=FSpaceStreetLife::Local(*Town,Foot);
	if (Mark.Act!=EAct::Seat || !bUse)
	{
		const auto From=Leg ? Route[Leg-1].Floor : Mark.Floor;
		const FVector Flat=FVector::VectorPlaneProject(Mark.Floor-From,Up);
		const double Along=FMath::Clamp((Foot-From).Dot(Flat)/FMath::Max(1.,Flat.SizeSquared()),.0,1.);
		double Z=FMath::Abs((Foot-From-(Mark.Floor-From)*Along).Dot(Up));
		Ramp=FMath::Max(Ramp,Z);
		if (FMath::Abs(At.X-442.04)<.85 && At.Y>908.19 && At.Y<914.889)
		{
			Z=FMath::Abs(At.Z-SpaceStairTreads::Folio.Support(At.Y,Walker.GetCapsuleComponent()->GetScaledCapsuleRadius()*.01))*100.;
			Tread=FMath::Max(Tread,Z);
		}
		if (Z>Height) { Height=Z; WorstLeg=Leg; }
		const double Level=(Foot-Route[0].Floor).Dot(Up);
		Top=FMath::Max(Top,Level);
		Low=FMath::Min(Low,Level);
		Travel+=FVector::VectorPlaneProject(Foot-Last,Up).Size();
		if (const double FrameCm=(Foot-Last).Size(); FrameCm>Jump)
		{
			Jump=FrameCm;
			JumpAt=Leg;
			JumpDt=PrevDt;
		}
		SlowDt=FMath::Max(SlowDt,Dt);
		PrevDt=Dt;
		if (Height>58.) { Error=FString::Printf(TEXT("floor lost at %d"),Leg); }
	}
	Last=Foot;
	if (!Life.bRendering) { return; }
	int32 Van=0,MovingHere=0;
	const auto Head=Walker.InteractionHeadCm();
	const auto Eye=Walker.LookDirection().GetSafeNormal();
	for (const FLane& Lane : Life.Network.Lanes)
	{
		for (const FVan& Car : Lane.Cars)
		{
			const auto& Rig=Life.Vans[Van++];
			const auto Pose=Lane.At(Car.S);
			const auto P=StreetTake::Point(At);
			const double Range=Pose.Point.Distance(P);
			if (Range>94.) { continue; }
			const auto* Body=Rig.Body.Get();
			if (!Body || !Body->IsVisible() || (Range<31. && !Body->IsCollisionEnabled()))
			{
				Error=TEXT("nearby vehicle body missing or collision disabled");
				return;
			}
			const auto Centre=Town->ToWorld(StreetTake::Vector(Pose.Point));
			if ((Body->GetComponentLocation()-Centre).Size()>2.)
			{
				Error=TEXT("rendered chassis diverged from its road");
				return;
			}
			if (FTraffic::Inside(Pose,P,-.227))
			{
				Error=TEXT("vehicle overlapped visitor");
				return;
			}
			Closest=FMath::Min(Closest,Range);
			if (Car.Speed>1.1)
			{
				++MovingHere;
				Traffic+=Dt*Car.Speed;
				if (Eye.Dot((Centre+Up*112.-Head).GetSafeNormal())>.662 && Range<58.) { ++Seen; }
			}
			if (Rig.bNear && Rig.Slide>.99 && Car.Open() && Rig.Door.IsValid() && Rig.Door->IsVisible())
			{
				const double Lift=Rig.Door->GetRelativeLocation().Z;
				if (Lift<71. || Lift>74.) { Error=TEXT("hatch did not rise"); return; }
			}
		}
	}
	Moving=FMath::Max(Moving,MovingHere);
	if ((++Scan%5)==1)
	{
		int32 Crowd=0;
		for (const auto& Npc:Town->Folk())
		{
			const auto* Person=Cast<ASpaceNpc>(Npc.Get());
			if (IsValid(Person) && !Person->IsHidden() && !Person->IsAway() && Person->HasAppearance() &&
				(Person->FloorPoint()-Foot).SizeSquared()<3900.*3900.) { ++Crowd; }
		}
		Pedestrians=FMath::Max(Pedestrians,Crowd);
	}
	for (const auto& Pole:Life.Posts)
	{
		if ((Pole.Origin-At).Size()>34.) { continue; }
		const auto& PhaseHere=Life.Network.Signals[Pole.Junction];
		int32 Showing=0;
		for (int I=0;I<3;++I)
		{
			const bool Visible=Pole.Lens[I].IsValid() && Pole.Lens[I]->IsVisible();
			if (Visible!=(static_cast<int>(PhaseHere.Light(Pole.Axis))==I)) { Error=TEXT("signal colour mismatch"); return; }
			Showing+=int(Visible);
		}
		for (int K=0;K<2;++K)
		{
			if (!Pole.Walk[K].IsValid() || Pole.Walk[K]->IsVisible()!=(int(PhaseHere.Walk(Pole.Axis))==K))
			{
				Error=TEXT("pedestrian repeater mismatch");
				return;
			}
		}
		Lights+=Showing;
	}
}


void FSpaceAvenueTake::ChooseChair(const ASpaceSite& Site)
{
	if (Seat || Route[Leg].Act!=EAct::Seat) { return; }
	const auto& Slots=Site.SmartObjects();
	auto Open=[&](FVector Target)
	{
		bool bFound=false;
		Slots.VisitOpenSlots(Target,1.881f,ESpaceSmartSlotKind::SitLoungeLow,true,[&](int32 Key,double)
		{
			FSpaceSmartObjectClaim Slot;
			if (Slots.GetSlotInfo(Key,Slot) && Slot.bHasSeatHip && Slot.PartId==TEXT("mkhs_designer_accent_armchair_1m")
				&& (Slot.SeatHipWorldCm+Up*20.-Target).Size()<53.) { bFound=true; }
		});
		return bFound;
	};
	if (Open(Route[Leg].Look)) { return; }
	const auto Other=Site.ToWorld(StreetTake::Vector(StreetPaths::ChairAims[1]));
	if (!Open(Other)) { return; }
	const FVector Prior=Route[Leg].Floor;
	Route[Leg].Look=Other;
	Route[Leg].Floor=Site.ToWorld(StreetTake::Vector(StreetPaths::ChairPath[4]));
	Expected+=2.*(Route[Leg].Floor-Prior).Size();
	Route.Insert(FPoint{Prior,Prior,TEXT("aisle"),.0},Leg+1);
	bArrived=false;
	Approach=Dwell=.0;
	Seat=1;
}

bool FSpaceAvenueTake::Focus(ASpaceCharacter& Walker,const FSpaceStreetLife& Life)
{
	using StreetVisit::EUse;
	const auto& Mark=Route[Leg];
	if (Mark.Speaks()) { return Attendant.IsValid() && Attendant->HasAppearance() && Walker.IsFocusingOn(Attendant.Get()); }
	if (Mark.Act==EAct::Seat) { return Walker.FocusPrompt()==TEXT("Sit in Lounge"); }
	if (!Walker.IsFocusingOn(Town.Get())) { return false; }
	const auto Control=Life.Target(*Town,Walker);
	switch (Mark.Act)
	{
	case EAct::Request:
		StartRequest=Life.RequestCount;
		return Control.Use==EUse::Cross && Control.Id==Mark.Code;
	case EAct::Bell: return Control.Use==EUse::Bell;
	case EAct::Bundle:
	case EAct::Load:
	{
		const bool bLoad=Mark.Act==EAct::Load;
		if (Control.Use!=(bLoad ? EUse::Post : EUse::Paper) || Control.Id<0) { return false; }
		const int32 Index=bLoad ? 4 : 0;
		const auto& Lane=Life.Network.Lanes[Index];
		const auto& Van=Lane.Cars[Control.Id];
		int32 Root=Control.Id;
		for (int32 I=0; I<Index; ++I) { Root+=static_cast<int32>(Life.Network.Lanes[I].Cars.size()); }
		const auto& Model=Life.Vans[Root];
		if (!Van.Open() || !Van.bBrake || Van.Speed>.0 || Van.S!=Lane.Stop || Van.bTaken || Van.Dwell<1.428 ||
			!Model.Door.IsValid() || !Model.Door->IsVisible() || Model.Door->GetRelativeLocation().Z<72. ||
			!Model.Bundle.IsValid() || Model.Bundle->IsVisible()==bLoad)
		{
			return false;
		}
		bDoor=true;
		Before=Van.Total;
		VanIndex=Control.Id;
		return true;
	}
	case EAct::Print: return Control.Use==EUse::Print;
	case EAct::Read: return Control.Use==EUse::Print && Life.Stop.Show<=.0;
	case EAct::Tin: return Control.Use==EUse::Tin && Control.Id==Mark.Code;
	case EAct::SetWheel: return Control.Use==EUse::Wheel && Life.Stop.Dial<=.0;
	case EAct::Reject:
	case EAct::Send: return Control.Use==EUse::Send && Life.Stop.Dial<=.0;
	case EAct::Receipt: return Control.Use==EUse::Pigeon;
	default: return false;
	}
}

void FSpaceAvenueTake::Answer(ASpaceGameMode& Game,const FString& Directory)
{
	using namespace SpaceStreetLifeSpeech;
	const auto& Mark=Route[Leg];
	const auto* Local=Attendant.Get();
	const bool bRecord=StreetTake::TraceClerk() && Leg+1==Route.Num();
	if (bRecord)
	{
		StreetTake::FaceSample(Id,Phase,Elapsed,Dwell,Attendant.Get());
		if (Phase==2)
		{
			if (!Local || Game.Menu().IsOpen()) { Error=TEXT("lost attendant or menu reopened"); return; }
			if (Dwell>.78) { Photo(Directory,Mark.Tag+TEXT("_quiet"),true); }
			if (Dwell>3.25) { Photo(Directory,Mark.Tag+TEXT("_later"),true); }
			// One full idle cycle. No animation overrides or camera locking.
			if (Dwell>7.15) { Next(); }
			return;
		}
	}
	if (Waiting>27.8) { Error=TEXT("no answer at the public counter"); return; }
	auto& Menu=Game.Menu();
	if (!Menu.IsOpen()) { return; }
	if (!Local || !Local->InDialogue() || Game.Dialogue.Speaker.Get()!=Local || Menu.Page().SpokenLine.IsEmpty())
	{
		Error=TEXT("silent greeting or different speaker");
		return;
	}
	if (!Game.Dialogue.Greeting.IsEmpty()) { Dwell=.0; return; }
	if (Dwell>.818) { Photo(Directory,Mark.Tag+(Phase ? TEXT("_reply") : TEXT("_hello")),true); }
	if (Dwell<(Phase ? 2.843 : 1.597)) { return; }
	if (Phase)
	{
		if (!Menu.Find(SpaceTalkRows::Leave)) { Error=TEXT("missing goodbye"); return; }
		Menu.Pick();
		if (Menu.IsOpen()) { Error=TEXT("conversation remained open"); return; }
		++Talks;
		if (bRecord)
		{
			Photo(Directory,Mark.Tag+TEXT("_cut"),true);
			Phase=2;
			Dwell=.0;
			return;
		}
		Next();
		return;
	}
	const auto& Visit=Town->StreetLife()->Stop;
	using StreetVisit::EIssue;
	const TCHAR* Row=nullptr;
	const TCHAR* Reply=nullptr;
	switch (Mark.Act)
	{
	case EAct::Volunteer:
		Row=TEXT("Can I help with the morning edition?");
		Reply=Visit.Page==EIssue::Asked ? Curb : Issue;
		break;
	case EAct::Binding: Row=TEXT("I brought a bundle."); Reply=Bind; break;
	case EAct::Return:
		bBack=Menu.Page().SpokenLine==Reprint;
		Row=TEXT("Who drew the map?");
		Reply=SpaceStreetLifeSpeech::Last;
		break;
	case EAct::Blend: Row=TEXT("Which blend are you looking for?"); Reply=Challenge; break;
	case EAct::Guess: Row=TEXT("Try this tag."); Reply=Mark.Code==0 ? Peel : Moss; break;
	case EAct::Harvest:
		Row=TEXT("Why do the tins have no price?"); Reply=Harvest; break;
	case EAct::Letter: Row=TEXT("Let me send that letter."); Reply=Letter; break;
	case EAct::Address: Row=TEXT("Who is the letter for?"); Reply=Address; break;
	case EAct::Relay: Row=TEXT("How far does the tube go?"); Reply=Relay; break;
	default: break;
	}
	if (!Row || !Menu.Find(Row))
	{
		Error=FString::Printf(TEXT("no option at %s"),*Mark.Tag);
		return;
	}
	Menu.Pick();
	if (!Reply || !Menu.IsOpen() || Menu.Page().SpokenLine!=Reply)
	{
		Error=FString::Printf(TEXT("unexpected response at %s"),*Mark.Tag);
		return;
	}
	if (Mark.Act==EAct::Guess && Mark.Code==0) { bWrong=Visit.Tasting==StreetVisit::ETea::Asked; }
	if (Mark.Act==EAct::Guess && Mark.Code==1) { bRight=Visit.Tasting==StreetVisit::ETea::Tasted; }
	if (Mark.Act==EAct::Address) { bReply=Visit.bAddress; }
	if (Mark.Act==EAct::Return && !bBack)
	{
		Error=TEXT("archivist did not remember the print");
		return;
	}
	Dwell=.0;
	++Phase;
}


void FSpaceAvenueTake::Press(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FSpaceStreetLife& Life,
	const FString& Directory,double Dt)
{
	using namespace StreetVisit;
	const auto& Mark=Route[Leg];
	Waiting+=Dt;
	Dwell+=Dt;
	if (Mark.Speaks()) { Answer(Game,Directory); return; }
	if (Game.Menu().IsOpen()) { Error=TEXT("unrequested menu"); return; }
	const bool Long=Mark.Act==EAct::Request || Mark.Act==EAct::WaitBrake || Mark.Act==EAct::WaitGap;
	if (Waiting>(Long ? 99. : 21.))
	{
		Error=FString::Printf(TEXT("did not complete %s"),*Mark.Tag);
		return;
	}
	const auto& Visit=Life.Stop;
	const auto& TrafficFlow=Life.Network;
	const auto& Street=TrafficFlow.Lanes[0];
	switch (Mark.Act)
	{
	case EAct::Request:
	{
		if (Life.RequestCount<=StartRequest || Life.LastRequest!=Mark.Code) { return; }
		const auto& Post=Life.Posts[Mark.Code];
		const auto& Cross=TrafficFlow.Signals[Post.Junction];
		// After the button press, look over the zebra. Keep the repeater
		// in frame as the vehicles clear, then step off the curb normally.
		if (Dwell>.421 && Route.IsValidIndex(Leg+1))
		{
			const auto Abs=FSpaceStreetLife::Local(*Town,Mark.Floor);
			const auto Delta=StreetTake::Vector(Cross.Centre)-Abs;
			const auto To=Abs+(Post.Axis==0 ? FVector(Delta.X,.0,.0) : FVector(.0,Delta.Y,.0));
			const auto Ahead=FVector::VectorPlaneProject(Town->ToWorld(To)-Mark.Floor,Up).GetSafeNormal();
			const auto Centre=Town->ToWorld(StreetTake::Vector(Cross.Centre));
			const auto Diagonal=FVector::VectorPlaneProject(Centre-Mark.Floor,Up).GetSafeNormal();
			const auto Aim=(Ahead*.586+Diagonal*.414+Up*.046).GetSafeNormal();
			ASpaceCharacter::FCommands Input;
			StreetTake::Look(Input,Up,Walker.LookDirection(),Aim,1.441*Dt);
			Walker.Script=Input;
		}
		if (!Cross.Walk(Post.Axis))
		{
			if (Dwell>2.45) { Photo(Directory,Mark.Tag+TEXT("_wait"),true); }
			return;
		}
		if (Life.WaitingAt!=Mark.Code || !Life.bInvited || Life.WaitingVisitor.Get()!=&Walker ||
			Cross.Light(Post.Axis)!=SpaceStreetFlow::ESignal::Green ||
			Cross.Light(1-Post.Axis)!=SpaceStreetFlow::ESignal::Red ||
			!Post.Walk[1].IsValid() || !Post.Walk[1]->IsVisible())
		{
			Error=TEXT("walk authorised under conflicting lamps"); return;
		}
		Photo(Directory,Mark.Tag+TEXT("_go"),true);
		++Requests;
		++Green;
		Next();
		return;
	}
	case EAct::WaitGap:
	{
		for (const auto& Van:Street.Cars)
		{
			const auto P=Street.At(Van.S);
			if (P.Point.X>362. && P.Point.X<398. && FMath::Abs(P.Point.Y-884.731)<4.8) { return; }
		}
		bClear=true;
		Next();
		return;
	}
	case EAct::WaitBrake:
	{
		const auto At=StreetTake::Point(FSpaceStreetLife::Local(*Town,StreetTake::Feet(Walker,Up)));
		if (YieldIndex==INDEX_NONE)
		{
			for (int32 I=0;I<static_cast<int32>(Street.Cars.size());++I)
			{
				const auto& Van=Street.Cars[I];
				const auto Pose=Street.At(Van.S);
				const double Gap=Pose.Ahead(At);
				if (Van.bYield && Van.Speed==.0 && Van.bBrake && Gap>2.77 && Gap<5.02 &&
					FMath::Abs(Pose.Right(At))<.6 && Life.Vans[I].Rear.IsValid() && Life.Vans[I].Rear->IsVisible())
				{
					YieldIndex=I;
					Before=Van.Total;
					Distance=Gap;
					Spent=.0;
					break;
				}
			}
			return;
		}
		const auto& Van=Street.Cars[YieldIndex];
		if (Van.Total!=Before || !Van.bBrake || !Van.bYield) { Error=TEXT("van rolled at the pedestrian"); return; }
		Spent+=Dt;
		if (Spent>.431) { Photo(Directory,TEXT("brake")); }
		if (Spent>1.875) { bBrake=true; Next(); }
		return;
	}
	case EAct::WaitAway:
	{
		if (YieldIndex<0) { Error=TEXT("did not witness yield"); return; }
		const auto& Van=Street.Cars[YieldIndex];
		if (Van.Total>Before+6.4 && !Van.bYield && Van.Speed>1.36)
		{
			bRelease=true;
			Photo(Directory,TEXT("off"));
			Next();
		}
		return;
	}
	case EAct::Bell:
		if (Visit.Page==EIssue::Asked && Dwell>.537)
		{
			Photo(Directory,TEXT("find"),true);
			++Acks;
			Next();
		}
		return;
	case EAct::Bundle:
	case EAct::Load:
	{
		const bool Mail=Mark.Act==EAct::Load;
		const auto& Lane=TrafficFlow.Lanes[Mail ? 4 : 0];
		if (VanIndex<0 || VanIndex>=static_cast<int32>(Lane.Cars.size())) { Error=TEXT("wrong courier"); return; }
		const auto& Car=Lane.Cars[VanIndex];
		if (!Car.bTaken || (Mail ? !Visit.bSent : Visit.Page!=EIssue::Bundle) || Dwell<.141) { return; }
		int32 Root=VanIndex;
		if (Mail) { for (int I=0; I<4; ++I) { Root+=static_cast<int32>(TrafficFlow.Lanes[I].Cars.size()); } }
		const auto& Rig=Life.Vans[Root];
		if (!Rig.Bundle.IsValid() || Rig.Bundle->IsVisible()!=Mail || Car.Total!=Before)
		{
			Error=TEXT("letter or paper did not change hands at rest"); return;
		}
		Photo(Directory,Mail ? TEXT("packed") : TEXT("paper_taken"),true);
		bSent=Mail;
		bDelivery=!Mail;
		++Acks;
		Next();
		return;
	}
	case EAct::Depart:
	{
		if (VanIndex<0) { Error=TEXT("mail van missing"); return; }
		const auto& Van=TrafficFlow.Lanes[4].Cars[VanIndex];
		if (Van.Total>Before+7.131 && Van.Hatch<=.0 && !Van.bBrake)
		{
			Photo(Directory,TEXT("loaded"));
			bAway=true;
			Next();
		}
		return;
	}
	case EAct::Print:
	case EAct::Read:
	{
		const auto* Part=Life.Objects.Platen.Get();
		if (!Part || !Part->IsVisible()) { Error=TEXT("press bed missing"); return; }
		const double Drop=19.565-FSpaceStreetLife::Local(*Town,Part->GetComponentLocation()).Z;
		if (Visit.Page==EIssue::Printing)
		{
			Roller=FMath::Max(Roller,Drop);
			if (Drop>.236) { bCrank=true; Photo(Directory,TEXT("down")); }
			return;
		}
		if (Visit.Page==EIssue::Bound && Visit.Show>0. && FMath::Abs(Drop)<.012)
		{
			if (!Game.StreetBook.Has(FSpaceStreetBook::EMemory::Edition)) { Error=TEXT("print not kept"); return; }
			Spent+=Dt;
			if (Spent>.433) { Photo(Directory,TEXT("edition"),true); }
			if (Spent>2.279)
			{
				++Reading;
				++Acks;
				Next();
			}
		}
		return;
	}
	case EAct::Seat:
	{
		if (!Walker.IsInSmartObjectSlot())
		{
			if (bSeatEntry && bLeave)
			{
				Last=StreetTake::Feet(Walker,Up);
				if ((Last-Mark.Floor).Size()>39. || Walker.GetCharacterMovement()->IsFalling())
				{
					Error=TEXT("reading room chair exit missed the aisle"); return;
				}
				bStood=true;
				++Acks;
				Next();
			}
			return;
		}
		const auto& Claim=Walker.ActiveSmartObjectClaim();
		if (!Claim.IsValid() || Claim.PartId!=TEXT("mkhs_designer_accent_armchair_1m") || !Claim.bHasSeatHip ||
			(Claim.SeatHipWorldCm+Up*20.-Mark.Look).Size()>51. || Walker.HasVisibleBackKit())
		{
			Error=TEXT("wrong chair or obstructed eye"); return;
		}
		bSeatEntry=true;
		ASpaceCharacter::FCommands Input;
		if (Dwell>.593 && Dwell<1.765) { Input.YawRad=.598*Dt; }
		if (Dwell>2.407) { Photo(Directory,TEXT("seated")); }
		if (Dwell>3.747 && !bLeave) { Input.bUse=bLeave=true; }
		Walker.Script=Input;
		return;
	}
	case EAct::Tin:
	case EAct::HoldLid:
	{
		const auto* Lid=Life.Objects.Cover[Mark.Code].Get();
		if (!Lid || !Lid->IsVisible()) { Error=TEXT("sample tin lid missing"); return; }
		const double Rise=FSpaceStreetLife::Local(*Town,Lid->GetComponentLocation()).Z-25.121;
		if (Mark.Act==EAct::HoldLid)
		{
			if (Visit.Held<=0. && FMath::Abs(Rise)<.007)
			{
				bClose=true;
				Photo(Directory,TEXT("closed"));
				Next();
			}
		}
		else if (Rise>.406 && Visit.Aroma==Mark.Code && Visit.Held>0.)
		{
			Photo(Directory,Mark.Tag+TEXT("_open"),true);
			if (Dwell>1.258)
			{
				++Mixed;
				++Acks;
				Next();
			}
		}
		return;
	}
	case EAct::SetWheel:
		if (Visit.Dial<=.0 && Visit.Bin==Mark.Code && Dwell>.926)
		{
			const auto* Dial=Life.Objects.Pointer.Get();
			if (!Dial || !Dial->IsVisible()) { Error=TEXT("selector missing"); return; }
			const auto Dir=Dial->GetRelativeTransform().GetUnitAxis(EAxis::Z);
			const double Target=FMath::Cos(FMath::DegreesToRadians(120.*Mark.Code));
			if (FMath::Abs(Dir.Z-Target)>.021) { Error=TEXT("route pointer missed detent"); return; }
			Photo(Directory,Mark.Tag+TEXT("_route"),true);
			++WheelCycles;
			++Acks;
			Next();
		}
		return;
	case EAct::Reject:
		if (Visit.Miss>0 && Visit.Wrong>.0 && Visit.Letter==ELetter::Cradle && Visit.Bin!=2 && Dwell>.573)
		{
			bEarly=true;
			Photo(Directory,TEXT("mismatch"),true);
			++Acks;
			Next();
		}
		return;
	case EAct::Send:
	{
		if (Visit.Letter<ELetter::Ascending) { return; }
		const auto* Carrier=Life.Objects.Capsule.Get();
		const auto* Handle=Life.Objects.Lever.Get();
		if (!Carrier || !Carrier->IsVisible() || !Handle || !Handle->IsVisible())
		{
			Error=TEXT("capsule or lever missing"); return;
		}
		if (Visit.Slide<.901 && Handle->GetRelativeTransform().GetUnitAxis(EAxis::Z).Z<.57) { bLetter=true; }
		const auto P=FSpaceStreetLife::Local(*Town,Carrier->GetComponentLocation());
		const auto ExpectedPose=CaseAt(Visit.Slide);
		if ((P-FVector(-61.06+ExpectedPose.Y,343.178,3.64+ExpectedPose.Z)).Size()>.014)
		{
			Error=TEXT("capsule departed pipe"); return;
		}
		Flight=FMath::Max(Flight,P.Z-5.256);
		if (Flight>2.403)
		{
			bTube=true;
			Photo(Directory,TEXT("overhead"));
		}
		if (Visit.Letter==ELetter::Landed && Dwell>5.775)
		{
			++Acks;
			Next();
			return;
		}
		// Real look input. Seeing the arch overhead is part of the journey.
		const auto View=Walker.LookDirection().GetSafeNormal();
		const auto Aim=(Carrier->GetComponentLocation()-Walker.InteractionHeadCm()).GetSafeNormal();
		ASpaceCharacter::FCommands Input;
		StreetTake::Look(Input,Up,View,Aim,2.336*Dt);
		Walker.Script=Input;
		return;
	}
	case EAct::Receipt:
		if (Visit.Letter==ELetter::Read && Dwell>.866 && Game.StreetBook.Has(FSpaceStreetBook::EMemory::Receipt))
		{
			bTicket=true;
			Photo(Directory,TEXT("collected"),true);
			++Acks;
			Next();
		}
		return;
	default: Error=TEXT("unsupported action"); return;
	}
}


void FSpaceAvenueTake::Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	ASpaceCharacter::FCommands Input;
	Walker.Script=Input;
	if (Finished() || !Route.IsValidIndex(Leg)) { return; }
	const auto* Site=Town.Get();
	const auto* Life=Site ? Site->StreetLife() : nullptr;
	if (!Life || !Life->bReady || Site->IsHidden() || Walker.IsDown())
	{
		Error=TEXT("street or visitor unavailable");
		return;
	}
	Elapsed+=Dt;
	const auto Foot=StreetTake::Feet(Walker,Up);
	if (!bUse && Route[Leg].Act==EAct::Seat) { ChooseChair(*Site); }
	const auto& Mark=Route[Leg];
	Observe(*Life,Walker,Foot,Dt);
	if (!Error.IsEmpty()) { return; }
	if (bUse) { Press(Game,Walker,*Life,Directory,Dt); return; }
	if (Walker.IsInSmartObjectSlot() || Game.Menu().IsOpen()) { Error=TEXT("unexpected interaction"); return; }
	const auto View=Walker.LookDirection().GetSafeNormal();
	const auto Head=Walker.InteractionHeadCm();
	const auto Ahead=FVector::VectorPlaneProject(View,Up).GetSafeNormal();
	const auto Right=Up.Cross(Ahead);
	const auto From=Leg ? Route[Leg-1].Floor : Mark.Floor;
	const auto Flat=FVector::VectorPlaneProject(Mark.Floor-From,Up);
	const auto Delta=FVector::VectorPlaneProject(Mark.Floor-Foot,Up);
	const double Gap=Delta.Size();
	const bool StopHere=Mark.Hold>.0;
	Approach+=Dt;
	const bool Hail=Mark.Act==EAct::Bundle || Mark.Act==EAct::Load;
	const double Grace=Hail && Gap<25. ? 111. : Mark.Act==EAct::Read ? 26. :
		Mark.Act==EAct::Seat || Mark.Speaks() ? 14.23 : 9.68;
	if (Approach>Grace+Mark.Hold+Flat.Size()/106.)
	{
		const auto P=FSpaceStreetLife::Local(*Site,Foot);
		const auto Missed=Life->Target(*Site,Walker);
		Error=FString::Printf(TEXT("stalled %d %s gap=%.1fcm local=(%.2f %.2f %.2f) use=%d/%d worker=%d"),
			Leg,*Mark.Tag,Gap,P.X,P.Y,P.Z,int(Missed.Use),Missed.Id,Attendant.IsValid());
		return;
	}
	bArrived|=Gap<(StopHere ? 6.1 : 9.14);
	FVector Aim=View;
	if (!bArrived)
	{
		const auto Face=Delta.GetSafeNormal();
		const auto Grade=Up.Dot(Mark.Floor-From)/FMath::Max(1.,Flat.Size());
		const double Strength=FMath::Clamp(Gap/(StopHere ? 55. : 38.),.218,1.);
		// Walk at the curb and in the shops. Cross on a fresh blue
		// phase, using the player's regular unmodified ground movement.
		Input.bWalk=!(Flat.Size()>824. && FMath::Abs(Grade)<.075 && Gap>323. && Face.Dot(Ahead)>.949 && Approach>.374);
		Input.Forward=Face.Dot(Ahead)*Strength;
		Input.Right=Face.Dot(Right)*Strength;
		Aim=(Face+Up*(Grade*.572-.054)).GetSafeNormal();
	}
	if (StopHere && (bArrived || Gap<136.))
	{
		if (Mark.Speaks() && !Attendant.IsValid())
		{
			using StreetVisit::EDesk;
			const auto Counter=Mark.Act>=EAct::Letter ? EDesk::Dispatch : Mark.Act>=EAct::Blend ? EDesk::Tea : EDesk::Library;
			for (const auto& Entry:Site->Folk())
			{
				auto* Person=Cast<ASpaceNpc>(Entry.Get());
				if (IsValid(Person) && (Person->WorkPost()-Mark.Floor).Size()<316. && Life->Desk(*Person)==Counter)
				{
					Attendant=Person;
					break;
				}
			}
		}
		auto Subject=Attendant.IsValid() ? Attendant->TalkPoint() : Mark.Look;
		if (Hail && bArrived)
		{
			// Watch the real approach from behind the curb, bringing the
			// loading handle into focus only on the last few metres.
			const bool Mail=Mark.Act==EAct::Load;
			const auto& Lane=Life->Network.Lanes[Mail ? 4 : 0];
			const double Due=Life->Due(Mail);
			if (Due>.0)
			{
				const auto Pose=Lane.At(Lane.Wrap(Lane.Stop-FMath::Min(Due,19.26)));
				const auto Cab=Site->ToWorld(StreetTake::Vector(Pose.Point))+Up*165.;
				Subject=FMath::Lerp(Mark.Look,Cab,StreetVisit::Smooth(Due/5.5));
			}
		}
		Aim=(Subject-Head).GetSafeNormal();
	}
	StreetTake::Look(Input,Up,View,Aim,(Hail && bArrived ? 1.931 : 2.64)*Dt);
	if (bArrived && !StopHere) { Next(); }
	else if (bArrived && Aim.Dot(View)>.995)
	{
		Dwell+=Dt;
		if (Dwell>Mark.Hold*.725 && !Hail) { Photo(Directory,Mark.Tag); }
		if (Hail && Dwell>.49)
		{
			const double Pending=Life->Due(Mark.Act==EAct::Load);
			if (Pending>=6.31 && Pending<=12.48) { Photo(Directory,Mark.Tag+TEXT("_approach"),true); }
		}
		if (Dwell>Mark.Hold)
		{
			if (Mark.Act==EAct::Walk) { Next(); }
			else if (Mark.Observes()) { bUse=true; Dwell=.0; }
			else if (Focus(Walker,*Life))
			{
				if (Hail) { Photo(Directory,Mark.Tag,true); }
				++Uses;
				if (!Mark.Speaks() && Mark.Act!=EAct::Request) { ++Pressed; }
				Input.bUse=bUse=true;
				Dwell=.0;
			}
		}
	}
	Walker.Script=Input;
}

bool FSpaceAvenueTake::Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const
{
	static const TCHAR* const Checks[]={
		TEXT("cross"),TEXT("brake"),TEXT("archive"),TEXT("folio"),
		TEXT("reading"),TEXT("courts"),TEXT("buyer"),TEXT("taste"),
		TEXT("link"),TEXT("ember"),TEXT("letter"),TEXT("tube"),
		TEXT("reply"),TEXT("courier"),TEXT("news"),TEXT("returning")};
	using Memory=FSpaceStreetBook::EMemory;
	using namespace StreetVisit;
	Walker.Script=ASpaceCharacter::FCommands();
	if (!Town.IsValid() || !Town->StreetLife() || Route.IsEmpty() || !IsScenario(Id)) { return false; }
	const auto* Life=Town->StreetLife();
	const auto& Visit=Life->Stop;
	const auto& Book=Game.StreetBook;
	const auto Delta=StreetTake::Feet(Walker,Up)-Route.Last().Floor;
	const double Gap=FVector::VectorPlaneProject(Delta,Up).Size();
	const double Z=Delta.Dot(Up);
	const double Look=Walker.LookDirection().Dot((Route.Last().Look-Walker.InteractionHeadCm()).GetSafeNormal());
	int32 Exchanges=0,Inputs=0;
	for (const auto& Mark:Route)
	{
		Exchanges+=int32(Mark.Speaks());
		Inputs+=int32(Mark.Act!=EAct::Walk && !Mark.Observes());
	}
	const bool Walked=Error.IsEmpty() && Leg==Route.Num() && Gap<22. && FMath::Abs(Z)<16. && Look>.934
		&& Travel>Expected*.879 && Travel<Expected*1.249 && Height<38. && Tread<24.5 && Jump<103.
		&& !Walker.IsDown() && !Walker.GetCharacterMovement()->IsFalling() && !Walker.IsInSmartObjectSlot()
		&& !Game.Menu().IsOpen() && Game.Books().Credits()==Credits && (Book.Save()&StartingBook)==StartingBook;
	const bool Actions=Uses==Inputs && Talks==Exchanges && Pressed==Acks && Life->bReady && Life->bRendering;
	bool Result=false;
	switch (Id)
	{
	case 292:
	case 297: Result=Requests==2 && Green==2 && Lights>0 && Moving>0 && Seen>0; break;
	case 293: Result=bClear && bBrake && bRelease && Distance>=2.77 && Distance<5.02 && Seen>0; break;
	case 294: Result=Visit.Page==EIssue::Asked && Top-Low>193.; break;
	case 295: Result=bDelivery && bDoor && bCrank && Reading==1 && Visit.Page==EIssue::Bound &&
		Book.Has(Memory::Edition) && Top-Low>594.; break;
	case 296: Result=bSeatEntry && bStood; break;
	case 298: Result=!bCrew || Visit.Tasting==ETea::Asked; break;
	case 299: Result=Mixed==2 && (!bCrew || (bWrong && bRight && Book.Has(Memory::Blend))); break;
	case 300: Result=!bCrew || Talks==1; break;
	case 301: Result=Mixed==1 && bClose; break;
	case 302: Result=!bCrew || Visit.bOrder; break;
	case 303: Result=WheelCycles==2 && bLetter && bEarly && bTube && Visit.Letter==ELetter::Landed; break;
	case 304: Result=bTicket && Book.Has(Memory::Receipt) && (!bCrew || (bReply && Book.Has(Memory::Letter))); break;
	case 305: Result=bDoor && bSent && bAway && Visit.bSent && Book.Has(Memory::Receipt); break;
	case 306: Result=Requests==1 && Green==1 && Seen>0 && Moving>0 && Lights>0; break;
	case 307: Result=Book.Has(Memory::Edition) && (!bCrew || bBack) && Reading>0 && Visit.Page==EIssue::Bound
		&& ((StartingBook&int(Memory::Edition)) || (bDoor && bCrank && bDelivery)); break;
	default: break;
	}
	// Exercise the game's own save path in memory. Keep the live visitor,
	// their guest booking and the player's on-disk profile untouched.
	bool Saved=true;
	if (Id==307)
	{
		const auto Record=MakeShared<FJsonObject>();
		Game.SaveReception(Record);
		FSpaceStreetBook Fresh;
		Fresh.ReadJson(&Record.Get(),TEXT("meridian_keepsakes_v1"));
		Saved=Fresh.Has(Memory::Edition) && Fresh.Save()==Book.Save();
		Record->RemoveField(TEXT("meridian_keepsakes_v1"));
		Fresh.ReadJson(&Record.Get(),TEXT("meridian_keepsakes_v1"));
		Saved=Saved && Fresh.Save()==0;
		Note+=FString::Printf(TEXT(", save_load=%d"),Saved);
	}
	const bool OK=Walked && Actions && Result && Saved;
	const auto Summary=Error.IsEmpty() ? FString() : FString(TEXT(" error="))+Error;
	Note+=FString::Printf(TEXT(", %s=%d legs=%d/%d travel=%.1f/%.1fm xy=%.1f z=%+.1f view=%.3f floor=%.1f@%d ramp=%.1f tread=%.1f jump=%.1f climb=%.2f use=%d/%d replies=%d/%d crew=%d people=%d"),
		Checks[Id-292],OK,Leg,Route.Num(),Travel*.01,Expected*.01,Gap,Z,Look,Height,WorstLeg,Ramp,Tread,Jump,(Top-Low)*.01,
		Uses,Inputs,Talks,Exchanges,bCrew,Pedestrians);
	Note+=FString::Printf(TEXT(" jump_leg=%d frame_ms=%.1f max_ms=%.1f"),JumpAt,JumpDt*1000.,SlowDt*1000.);
	Note+=FString::Printf(TEXT(" moving=%d seen=%d travelled=%.1fm nearest=%.2fm green=%d calls=%d holds=%u goes=%u brake=%d stop=%.2f release=%d"),
		Moving,Seen,Traffic,Closest,Green,Requests,Life->Holds-HoldStart,Life->Releases-ReleaseStart,bBrake,Distance,bRelease);
	Note+=FString::Printf(TEXT(" booked=%d/%d paper=%d print=%d roller=%.1fcm tea=%d retry=%d dial=%d tube=%.2fm receipt=%d post=%d away=%d return=%d secs=%.1f prompt=%s%s"),
		StartingBook,Book.Save(),bDelivery,Reading,Roller*100.,Mixed,bWrong,WheelCycles,Flight,bTicket,bSent,bAway,bBack,Elapsed,
		*Walker.FocusPrompt(),*Summary);
	return OK;
}
