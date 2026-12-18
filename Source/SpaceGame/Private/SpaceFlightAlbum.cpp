#include "SpaceGameMode.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "SpaceCharacter.h"
#include "SpaceDayTripLines.h"
#include "SpaceFlightMemory.h"
#include "SpaceFlightPrint.h"
#include "SpaceMenu.h"
#include "SpacePaint.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceUi.h"
#include "UObject/StrongObjectPtr.h"

struct FSpaceFlightAlbum
{
	TWeakObjectPtr<ASpaceNpc> Friend;
	uint32 Voice = 0;
	SpaceTripCamera::FFocus Focus;
	SpaceTripCamera::FFrame Frame;
	FQuat LastView = FQuat::Identity;
	bool bFoundView = false;
	bool bRequested = false;
	bool bSaidReady = false;
	bool bPrinted = false;
	bool bSaidPrint = false;
	double ReadyAge = 0.;
	double AirTime = 0.;
	double FiledAge = 0.;
	double ShutterTime = 0.;
	FSpaceFlightPrint Print;
	TSharedPtr<FSpaceFlightMemory> Negative;
};

const TCHAR* ASpaceGameMode::InviteForFlight(ASpaceNpc& Local, const bool bInPerson)
{
	namespace Line = SpaceDayTrip::Lines;
	const auto* Person = Factions.Person(Local.Person());
	if (!Person || Person->CallDay<0 || Person->CallSeed!=Local.SpeakerSeed() || !CanInviteForFlight(Local) ||
		(bInPerson && Dialogue.Speaker.Get()!=&Local)) { return Line::Duties; }
	if (Ship->NavigatorSeatOccupied() || (FlightGuest.IsValid() && FlightGuest->OnDayTrip())) { return Line::Occupied; }
	if (!Local.DayTripReady(bInPerson)) { return Line::Duties; }
	if (!Ship->IsRampOpen() || !Ship->IsRampGoingOpen() || Ship->AreDoorsLocked()) { return Line::Ramp; }
	if (!Local.TakeFlightWith(*Ship,*Walker,bInPerson)) { return Line::Obstructed; }
	FlightGuest = &Local;
	FlightAlbum = MakeShared<FSpaceFlightAlbum>();
	FlightAlbum->Friend = &Local;
	FlightAlbum->Voice = Person->CallSeed;
	if (LocalGuide.Get() == &Local) { LocalGuide.Reset(); GuidePath = FGuidePath{}; }
	return Line::Accept[Person->Seed%3u];
}

bool ASpaceGameMode::PhotoRequested() const
{
	return FlightAlbum && FlightAlbum->bRequested;
}

bool ASpaceGameMode::AskForPicture(ASpaceNpc& Guest)
{
	if (!FlightAlbum || FlightAlbum->Friend.Get()!=&Guest || !Guest.OnDayTrip() || Guest.WalkingHome()
		|| FlightAlbum->Print.Camera || FlightAlbum->Voice!=Guest.SpeakerSeed()) { return false; }
	auto& Frame = *FlightAlbum;
	Frame.bRequested = true;
	Frame.bSaidReady = false;
	Frame.Focus = {};
	Frame.ReadyAge = 0.;
	Frame.bFoundView = false;
	return true;
}

bool ASpaceGameMode::ReleaseShutter()
{
	if (!FlightAlbum || !FlightAlbum->Focus.Ready() || !FlightGuest.IsValid() || FlightGuest!=FlightAlbum->Friend ||
		!FlightGuest->InOtherSeat() || !Ship || !Ship->HasPilot() || Ship->IsLanded() || Ship->IsMapOpen() ||
		!FlightAlbum->bRequested || FlightAlbum->Print.Camera || MenuStack.IsOpen()) { return false; }
	auto& Frame = *FlightAlbum;
	if (Frame.bPrinted || !Frame.Print.Start(*GetWorld())) { return false; }
	Frame.ShutterTime = FPlatformTime::Seconds();
	Frame.Negative = MakeShared<FSpaceFlightMemory>();
	Frame.Negative->Day = Economy.Day();
	Frame.Negative->View = FrameKind(Frame.Frame);
	Frame.Negative->HeightM = FMath::RoundToInt(FMath::Clamp(Frame.Frame.HeightM,30.,1.e9));
	UE_LOG(LogTemp,Display,TEXT("[flight-print] exposed person=%d altitude=%d view=%d"),
		FlightGuest->Person(),Frame.Negative->HeightM,int32(Frame.Negative->View));
	return true;
}

void ASpaceGameMode::TickFlightCamera(const double Dt)
{
	using namespace SpaceTripCamera;
	if (!FlightAlbum) { return; }
	auto& Frame = *FlightAlbum;
	ASpaceNpc* Guest = Frame.Friend.Get();
	if (!Guest || !Guest->OnDayTrip() || FlightGuest.Get()!=Guest || Guest->SpeakerSeed()!=Frame.Voice || !Ship)
	{
		FlightAlbum.Reset();
		return;
	}
	if (Frame.Print.Result)
	{
		const auto& Result = Frame.Print.Result;
		const bool bReady = Result->Complete.Load();
		const double Delay = FPlatformTime::Seconds()-Frame.ShutterTime;
		if (bReady || Delay>8.)
		{
			if (bReady && !Result->Jpeg.IsEmpty())
			{
				Frame.Negative->Jpeg.Append(Result->Jpeg.GetData(),int32(Result->Jpeg.Num()));
				Frame.bPrinted = true;
				Frame.bSaidPrint = false;
				Frame.FiledAge = 0.;
				UE_LOG(LogTemp,Display,TEXT("[flight-print] developed %dx%d %d bytes %.3fs"),
					Result->Size.X,Result->Size.Y,Frame.Negative->Jpeg.Num(),Delay);
			}
			else
			{
				UE_LOG(LogTemp,Warning,TEXT("[flight-print] failed after %.2fs ready=%d"),Delay, bReady?1:0);
				Announce(TEXT("Camera unavailable. Try again in a moment."));
				Frame.Negative.Reset();
				Frame.bPrinted = false;
			}
			Frame.Print = {};
		}
	}
	auto* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager || !Guest->InOtherSeat() || !Ship->HasPilot() ||
		MenuStack.IsOpen() || Ship->IsMapOpen() || Ship->IsWrecked())
	{
		Frame.Focus = {};
		Frame.bFoundView = false;
		return;
	}
	const auto Facing = PC->PlayerCameraManager->GetCameraRotation().Quaternion();
	Frame.Frame.TurnDegS = Frame.bFoundView && Dt>.00001 ? FMath::RadiansToDegrees(Frame.LastView.AngularDistance(Facing))/Dt : 999.;
	Frame.LastView = Facing;
	Frame.bFoundView = true;
	Frame.Frame.LookingAtGuest = !Ship->IsThirdPersonCamera() && (Ship->IsPortGlanceHeld() || Ship->IsLookingAft());
	Frame.Frame.HeightM = Ship->AltitudeM();
	Frame.Frame.SpeedMps = Ship->SpeedMps();
	Frame.Frame.Airborne = !Ship->IsLanded();
	if (Frame.Frame.Airborne) { Frame.AirTime += Dt; }
	Frame.Focus.Update(Frame.Frame,Dt,Frame.Print.Result.IsValid(),Frame.bPrinted);
	Frame.ReadyAge = Frame.Focus.Ready() ? Frame.ReadyAge+Dt : 0.;
	if (Frame.bPrinted) { Frame.FiledAge+=Dt; }
	if (!bScripted && PC->WasInputKeyJustPressed(EKeys::Period))
	{
		if (!Frame.bRequested) { AskForPicture(*Guest); }
		else if (Frame.Focus.Ready()) { ReleaseShutter(); }
	}
}

const TCHAR* ASpaceGameMode::FlightCameraRemark(const ASpaceNpc& Who)
{
	if (!FlightAlbum || FlightAlbum->Friend.Get()!=&Who || !PhotoRequested()) { return nullptr; }
	auto& Frame = *FlightAlbum;
	if (Frame.bPrinted && !Frame.bSaidPrint)
	{
		Frame.bSaidPrint = true;
		return SpaceDayTrip::Lines::Print;
	}
	if (!Frame.bSaidReady && Frame.Focus.Ready() && Frame.ReadyAge>.32 && !Frame.Print.Result && !Frame.bPrinted)
	{
		Frame.bSaidReady = true;
		return SpaceDayTrip::Lines::Steady;
	}
	return nullptr;
}

void ASpaceGameMode::FileFlightPicture(FSpacePerson& Person)
{
	if (FlightAlbum && FlightAlbum->Friend.Get()==InvitedGuest(Person.Id) && Person.CallSeed==FlightAlbum->Voice &&
		FlightAlbum->bPrinted && FlightAlbum->Negative && !FlightAlbum->Negative->Jpeg.IsEmpty())
	{
		Person.FlightPrint = FlightAlbum->Negative;
		Person.HighestFlightM = FMath::Max(Person.HighestFlightM,Person.FlightPrint->HeightM);
	}
}

bool ASpaceGameMode::CanSeePicture(const int32 Id) const
{
	const auto* Person = Factions.Person(Id);
	return Person && Person->FlightPrint.IsValid();
}

const TCHAR* ASpaceGameMode::PictureReply(const int32 Id) const
{
	const auto* Person = Factions.Person(Id);
	return Person && Person->FlightPrint ? Person->FlightPrint->Reply(Person->CallSeed) : SpaceDayTrip::Lines::Remember;
}

void ASpaceGameMode::DrawFlightCamera(const FSpacePaint& P, const float Width) const
{
	using namespace SpaceTripCamera;
	using namespace SpaceUi;
	if (!FlightAlbum || !Ship || Ship->IsMapOpen() || !FlightGuest.IsValid() || !FlightGuest->InOtherSeat() ||
		!Ship->HasPilot() || Ship->IsInspectingDash() || Width<820.f) { return; }
	const auto& Album = *FlightAlbum;
	FString Label;
	bool bCanPress = false;
	if (!Album.bRequested)
	{
		if (!Ship->ShowsFlightHints() || (!Ship->IsPortGlanceHeld() &&
			(!Album.Frame.Airborne || Album.AirTime<1. || Album.AirTime>9.))) { return; }
		Label = TEXT("Ask for a photo");
		bCanPress = true;
	}
	else
	{
		switch (Album.Focus.Hint)
		{
			case EHint::Hidden: return;
			case EHint::Climb: Label = TEXT("Climb above 30 m"); break;
			case EHint::Slow: Label = Album.Frame.HeightM>=1800. ? TEXT("Ease below 280 m/s") : TEXT("Ease below 75 m/s"); break;
			case EHint::Steady: Label = TEXT("Hold the view steady"); break;
			case EHint::Ready: Label = Album.Frame.LookingAtGuest ? TEXT("Take a portrait") : TEXT("Take a photo"); bCanPress = true; break;
			case EHint::Developing: Label = TEXT("Developing"); break;
			case EHint::Filed:
				if (Album.FiledAge>5.) { return; }
				Label = TEXT("Return home to keep it");
				break;
		}
	}
	const float X = 34.f, Y = 174.f;
	const float W = FMath::Max(265.f,P.Measure(Label,19.f)+96.f);
	const auto Colour = bCanPress ? Amber : Glass;
	P.Rect(X,Y,W,68.f,FLinearColor(.003f,.011f,.019f,.86f));
	P.Rect(X,Y,2.f,68.f,Colour);
	SpaceUi::Label(P,TEXT("Window seat"),X+15.f,Y+8.f,13.f,Colour);
	if (bCanPress) { Key(P,TEXT("."),Label,X+15.f,Y+30.f); }
	else { P.Text(Label,X+15.f,Y+33.f,19.f,Ink); }
	if (Album.bRequested && Album.Focus.Settled>0.)
	{
		P.Rect(X,Y+66.f,W*float(Album.Focus.Settled/Exposure),2.f,Amber);
	}
}

void ASpaceGameMode::ShowPicture(FSpaceMenuPage& Page, const int32 Id)
{
	const auto* Person = Factions.Person(Id);
	if (!Person || !Person->FlightPrint) { return; }
	const auto Image = Person->FlightPrint;
	auto Print = MakeShared<TStrongObjectPtr<UTexture2D>>(Image->Develop());
	const FString Name = Image->Title();
	const FString Caption = FString::Printf(TEXT("DAY %d   /   %d M"),Image->Day,Image->HeightM);
	const bool bDirect = !Page.SpokenLine.IsEmpty();
	const FString Quote = PictureReply(Id);
	Page.Art = [Print,Name,Caption,bDirect,Quote](const FSpacePaint& P, float X, float Y, float W, float H, int32)
	{
		using namespace SpaceUi;
		using FP = FSpacePaint;
		auto* Texture = Print->Get();
		if (!Texture || !Texture->GetSizeY()) { return; }
		const float Aspect = float(Texture->GetSizeX())/Texture->GetSizeY();
		const float MaxHeight = FMath::Max(32.f,H-(bDirect?65.f:210.f));
		const float PhotoW = FMath::Min(W-20.f,MaxHeight*Aspect);
		const float PhotoH = PhotoW/Aspect;
		const float L = X+.5f*(W-PhotoW);
		const float T = Y+(bDirect?H-PhotoH-53.f:20.f);
		P.Rect(L-9.f,T-9.f,PhotoW+18.f,PhotoH+58.f,FLinearColor(.002f,.013f,.02f,.96f));
		P.Picture(Texture,L,T,PhotoW,PhotoH);
		P.Rect(L,T+PhotoH+13.f,3.f,22.f,Amber);
		P.Text(Name,L+14.f,T+PhotoH+12.f,19.f,Ink,FP::Left,FP::Bold);
		if (PhotoW>385.f) { P.Text(Caption,L+PhotoW-6.f,T+PhotoH+15.f,15.f,Glass,FP::Right,FP::Mono); }
		if (!bDirect)
		{
			SpaceUi::Wrapped(P,Quote,X+15.f,T+PhotoH+71.f,W-30.f,22.f,Ink,1.31f,FP::Regular,4);
		}
	};
}
