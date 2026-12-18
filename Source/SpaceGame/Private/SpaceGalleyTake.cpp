#include "SpaceGalleyTake.h"

#include "Camera/CameraActor.h"
#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMetaHuman.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

void FSpaceGalleyTake::Start()
{
	*this = FSpaceGalleyTake();
}

void FSpaceGalleyTake::Next(EStep NewStep)
{
	Step = NewStep;
	Time = 0.;
	bShot = false;
	bMeasured = false;
}

void FSpaceGalleyTake::Fail(const FString& Reason)
{
	if (Step == EStep::Failed) { return; }
	Error = FString::Printf(TEXT("At %d, %s"), static_cast<int32>(Step), *Reason);
	Next(EStep::Failed);
}

void FSpaceGalleyTake::Measure(ASpaceCharacter& Walker)
{
	const UStaticMeshComponent* Mug = Walker.HandItem();
	USkeletalMeshComponent* Body = Walker.GetMesh();
	const USkeletalMeshComponent* Face = SpaceMetaHuman::FindFaceComponent(&Walker);
	if (!Mug || !Body || !Face || !Mug->IsVisible()) { return; }
	// Test the mesh in its final attached transform. Only use the skull
	// estimate when a non-MetaHuman head is selected.
	const FVector Rim = Mug->GetComponentTransform().TransformPosition(FVector(0., -3.91, 11.8));
	const FName Top(TEXT("FACIAL_C_LipUpper")), Lower(TEXT("FACIAL_C_LipLower"));
	const bool bLips = Face->DoesSocketExist(Top) && Face->DoesSocketExist(Lower);
	const FVector Up = Walker.GetActorUpVector();
	const FVector Jaw = bLips ? (Face->GetSocketLocation(Top) + Face->GetSocketLocation(Lower)) * .5 :
		Body->GetSocketLocation(TEXT("head")) + Walker.GetActorForwardVector()*11.4 - Up*3.3;
	if (Rim.ContainsNaN() || Jaw.ContainsNaN()) { Fail(TEXT("Invalid hand transform")); return; }
	const double Gap = FVector::Dist(Rim, Jaw);
	const double Slope = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Mug->GetUpVector(), Up), -1., 1.)));
	ClosestCm = FMath::Min(ClosestCm, Gap);
	WorstCm = FMath::Max(WorstCm, Gap);
	Tilt = FMath::Max(Tilt, Slope);
	++FramesAtLip;
	bUsedLip |= bLips;
	if (Walker.IsInSmartObjectSlot())
	{
		const FVector Contact = Walker.ActiveSmartObjectClaim().SeatHipWorldCm;
		SeatCm = FVector::Dist(Contact, Body->GetSocketLocation(TEXT("pelvis")));
	}
	if (!bMeasured)
	{
		bMeasured = true;
		const FTransform& Pose = Body->GetComponentTransform();
		const FVector MouthLocal = Pose.InverseTransformPosition(Jaw) - Pose.InverseTransformPosition(Body->GetSocketLocation(TEXT("head")));
		UE_LOG(LogTemp, Display, TEXT("[auto-qa] VESSEL phase=%d lips=%d mouth_from_head=%s rim_error=%s grip=%s gap=%.2f tilt=%.1f hip=%.1f"),
			static_cast<int32>(Step), bLips, *MouthLocal.ToString(), *Pose.InverseTransformVector(Rim-Jaw).ToString(),
			*Mug->GetAttachSocketName().ToString(), Gap, Slope, SeatCm);
	}
}

bool FSpaceGalleyTake::ChooseSeat(ASpaceCharacter& Walker, ASpaceSite& Site, APlanetActor& World)
{
	// Pick an unoccupied customer seat near this particular server.
	const auto& Slots = Site.SmartObjects();
	const FVector Up = Site.GetActorUpVector();
	const FVector Here = Walker.GetActorLocation();
	FCollisionQueryParams Probe(TEXT("GalleySeat"), true, &Walker);
	double Cost = TNumericLimits<double>::Max();
	FVector Entry, Ahead;
	Slots.VisitOpenSlots(Here, 125.f, ESpaceSmartSlotKind::SitAny, true, [&](int32 Id, double Sq)
	{
		FSpaceSmartObjectClaim Option;
		if (!Slots.GetSlotInfo(Id, Option) || !Option.bHasSeatHip) { return; }
		const bool bCafe = (Option.SlotKindMask & (ESpaceSmartSlotKind::SitDinerBooth | ESpaceSmartSlotKind::SitBarStoolHigh)) != 0;
		const double Price = FMath::Sqrt(Sq) + (bCafe ? 0. : 2500.);
		if (Price >= Cost) { return; }
		const FVector At = Option.EntryStandWorldCm;
		FHitResult Floor;
		if (!Site.GetWorld()->LineTraceSingleByChannel(Floor, At + Up * 39., At - Up*65., ECC_Visibility, Probe)
			|| FVector::DotProduct(Floor.ImpactNormal, Up) < .75) { return; }
		if (Site.GetWorld()->SweepTestByChannel(Floor.ImpactPoint + Up*47., Floor.ImpactPoint + Up*153.,
			FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(28.f), Probe)) { return; }
		Cost = Price;
		Slot = Id;
		Entry = Floor.ImpactPoint;
		Ahead = FVector::VectorPlaneProject(Option.SeatHipWorldCm - Entry, Up).GetSafeNormal(UE_SMALL_NUMBER, Option.FacingWorld);
		SeatName = Option.PartId + TEXT("/") + Option.SlotName;
	});
	if (Slot == INDEX_NONE) { return false; }
	Walker.PlaceOnFloor(&World, Entry, Ahead);
	UE_LOG(LogTemp, Display, TEXT("[auto-qa] SEAT #%d %s approach=%s"), Slot, *SeatName,
		*Site.GetActorTransform().InverseTransformPositionNoScale(Entry).ToString());
	return true;
}

void FSpaceGalleyTake::Visit(ASpaceGameMode& Realm, ASpaceCharacter& Walker, ASpaceSite& Site, APlanetActor& World,
	ACameraActor& Camera, bool& bExternal, const FString& Folder, const double Dt)
{
	using namespace SpaceRefreshment;
	Time += Dt;
	FSpaceMenu& Menu = Realm.Menu();
	const FPortion& Cup = Walker.Drink();
	ASpaceCharacter::FCommands Cmd;
	const auto Pick = [&](const TCHAR* Line)
	{
		if (Menu.IsOpen() && Menu.Find(Line)) { Menu.Pick(); return true; }
		return false;
	};
	const auto Still = [&](const TCHAR* Label)
	{
		if (bShot || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Folder, true);
		const FString Path = Folder / FString::Printf(TEXT("galley_%02d_%s.png"), ++Stills, Label);
		FScreenshotRequest::RequestScreenshot(Path, true, false);
		bShot = true;
	};
	const auto SideView = [&](double Angle, double Range)
	{
		const FVector Up = Walker.GetActorUpVector();
		const FVector Front = Walker.GetActorForwardVector();
		const FVector Head = Walker.GetMesh()->GetSocketLocation(TEXT("head"));
		const FVector Eye = Head + Up * 4. + Front.RotateAngleAxis(Angle, Up) * Range;
		const FVector Target = Head + Front * 9. - Up * 12.;
		Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Target-Eye, Up).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(49.f);
		if (APlayerController* PC = Cast<APlayerController>(Walker.GetController())) { PC->SetViewTarget(&Camera); }
		bExternal = true;
	};
	if (Step != EStep::Done && Step != EStep::Failed && Time > 5.)
	{
		Fail(Walker.FocusPrompt() + TEXT(" timeout"));
	}
	switch (Step)
	{
	case EStep::Approach:
		if (Time > .55)
		{
			for (AActor* Actor : Site.Folk())
			{
				ASpaceNpc* Local = Cast<ASpaceNpc>(Actor);
				if (!Local || !Local->CanConverse() || Local->Person() < 0 ||
					(Local->Trade() != TEXT("bartender") && Local->Trade() != TEXT("barista") && Local->Trade() != TEXT("barkeep"))) { continue; }
				FVector Floor;
				if (!Local->FindTalkApproach(&Walker, Floor)) { continue; }
				Server = Local;
				Before = Realm.Books().Credits();
				Walker.PlaceOnFloor(&World, Floor, (Local->FloorPoint()-Floor).GetSafeNormal());
				Next(EStep::Talk);
				break;
			}
		}
		break;
	case EStep::Talk:
		if (Server.IsValid() && Server->HasAppearance())
		{
			const FVector Up = Walker.GetActorUpVector();
			const FVector Front = FVector::VectorPlaneProject(Walker.LookDirection(), Up).GetSafeNormal();
			const FVector Aim = (Server->GetActorLocation()+Server->GetActorUpVector()*48.-Walker.InteractionHeadCm()).GetSafeNormal();
			const double Yaw = FMath::Atan2(FVector::DotProduct(Aim, FVector::CrossProduct(Up, Front)), FVector::DotProduct(Aim, Front));
			Cmd.YawRad = FMath::Clamp(Yaw, -.18, .18);
			Cmd.PitchRad = FMath::Clamp(FMath::Asin(FVector::DotProduct(Aim, Up))-Walker.LookPitchRad(), -.15, .15);
			if (Time > .4 && Walker.IsFocusingOn(Server.Get()) && FMath::Abs(Yaw) < .15)
			{
				Cmd.bUse = true;
				Next(EStep::Ask);
			}
		}
		break;
	case EStep::Ask:
		if (Time > .84 && Pick(TEXT("What's brewing?"))) { Next(EStep::Order); }
		break;
	case EStep::Order:
		if (Time > .58) { Still(TEXT("menu")); }
		if (Time > 1.26 && Pick(TEXT("Kharis spice tea")))
		{
			bPaid = Realm.Books().Credits() == Before-Cost(EDrink::Spice) && Cup.bOut && Cup.Drink == EDrink::Spice
				&& Cup.Remaining == 3 && !Menu.Find(TEXT("What's brewing?"));
			if (bPaid) { Next(EStep::Goodbye); }
			else { Fail(TEXT("Order or balance incorrect")); }
		}
		break;
	case EStep::Goodbye:
		if (Time > .6) { Still(TEXT("served")); }
		if (Time > 1.58 && Pick(TEXT("See you"))) { Next(EStep::Standing); }
		break;
	case EStep::Standing:
		if (!Menu.IsOpen())
		{
			Cmd.PitchRad = FMath::Clamp(-.36-Walker.LookPitchRad(), -.04, .04);
			Cmd.bFire = Time >= .84 && !Cup.IsSipping() && Cup.Remaining == 3;
			if (Cup.Time >= .18f && Cup.Time <= .76f && Walker.HandItem())
			{
				const auto* PC = Cast<APlayerController>(Walker.GetController());
				if (PC && PC->PlayerCameraManager && PC->GetViewTarget() == &Walker)
				{
					const auto& View = *PC->PlayerCameraManager;
					const auto Rim = Walker.HandItem()->GetComponentTransform().TransformPosition(FVector(0.,-3.91,11.8));
					const FVector Ray = View.GetCameraRotation().UnrotateVector(Rim - View.GetCameraLocation());
					const double Half = FMath::Max(1., Ray.X * FMath::Tan(FMath::DegreesToRadians(View.GetFOVAngle())*.5));
					const double Frame = FMath::Max(FMath::Abs(Ray.Y/Half), FMath::Abs(Ray.Z/Half)*16./9.);
					if (Ray.X > 3. && Frame < .94 && Walker.HandItem()->IsVisible())
					{
						++InView;
						BestView = FMath::Min(BestView, Frame);
						if (Cup.Time > .33f) { Still(TEXT("first_person")); }
					}
				}
				if (Cup.Time > .60f) { Still(TEXT("first_person")); }
			}
			if (!Cup.IsSipping() && Cup.Remaining == 2)
			{
				++Swallows;
				Cmd.bToggleDrink = true;
				Next(EStep::Stow);
			}
		}
		break;
	case EStep::Stow:
		if (Time > .22)
		{
			if (Cup.bOut || !Walker.HandItem() || Walker.HandItem()->IsVisible()) { Fail(TEXT("Could not stow")); break; }
			Cmd.bToggleDrink = true;
			Next(EStep::Unpack);
		}
		break;
	case EStep::Unpack:
		if (Time > .28)
		{
			bStowChecked = Cup.bOut && Cup.Remaining == 2 && Walker.HandItem() && Walker.HandItem()->IsVisible();
			if (!bStowChecked) { Fail(TEXT("Could not recover cup")); break; }
			Walker.SetFirstPerson(false);
			Next(EStep::FindSeat);
		}
		break;
	case EStep::FindSeat:
		if (Time > .52)
		{
			if (!ChooseSeat(Walker, Site, World)) { Fail(TEXT("No suitable unreserved seat")); break; }
			Next(EStep::Sit);
		}
		break;
	case EStep::Sit:
		if (Walker.IsInSmartObjectSlot())
		{
			bSeat = Walker.ActiveSmartObjectClaim().SlotId == Slot && Walker.ActiveSmartObjectClaim().bHasSeatHip;
			if (bSeat) { Next(EStep::Seated); }
			else { Fail(TEXT("Different seat")); }
		}
		else
		{
			Cmd.PitchRad = FMath::Clamp(-.76-Walker.LookPitchRad(), -.072, .072);
			if (Time > .74 && Walker.FocusPrompt().StartsWith(TEXT("Sit"))) { Cmd.bUse = true; }
		}
		break;
	case EStep::Seated:
	case EStep::FinishCup:
	{
		const bool bLast = Step == EStep::FinishCup;
		if (!Walker.IsInSmartObjectSlot()) { Fail(TEXT("Lost seat")); break; }
		if (Time > .38 && !bSide) { SideView(bLast ? -47. : 78., bLast ? 148. : 123.); bSide = true; }
		Cmd.bFire = Time >= .78 && !Cup.IsSipping() && Cup.Remaining == (bLast ? 1 : 2);
		if (Cup.Time >= .93f && Cup.Time <= 1.41f)
		{
			Measure(Walker);
			if (Cup.Time >= 1.09f) { Still(bLast ? TEXT("front") : TEXT("profile")); }
		}
		if (!Cup.IsSipping() && Cup.Remaining == (bLast ? 0 : 1))
		{
			++Swallows;
			if (bLast)
			{
				if (Cup.bOut || !Cup.CanReceive() || (Walker.HandItem() && Walker.HandItem()->IsVisible()))
				{
					Fail(TEXT("Vessel still in hand"));
					break;
				}
				Still(TEXT("empty"));
				Cmd.bUse = true;
				Next(EStep::Leave);
			}
			else { bSide = false; Next(EStep::FinishCup); }
		}
		break;
	}
	case EStep::Leave:
		if (Time > .6)
		{
			FSpaceSmartObjectClaim Seat;
			bLeave = !Walker.IsInSmartObjectSlot() && Site.SmartObjects().GetSlotInfo(Slot, Seat)
				&& Seat.ClaimHandle == INDEX_NONE && Realm.Books().Credits() == Before - Cost(EDrink::Spice);
			SideView(43., 212.);
			Next(EStep::Done);
		}
		break;
	default:
		break;
	}
	Walker.Script = Cmd;
}

bool FSpaceGalleyTake::Finish(FString& Note) const
{
	Note = FString::Printf(TEXT("order=%d stored=%d seat=%d exit=%d sips=%d contact=%d live_lips=%d view=%d/%.2f rim=%.2f..%.2fcm tilt=%.1f hip=%.2fcm step=%d %s %s"),
		bPaid, bStowChecked, bSeat, bLeave, Swallows, FramesAtLip, bUsedLip, InView, BestView, ClosestCm, WorstCm, Tilt, SeatCm,
		static_cast<int32>(Step), *SeatName, *Error);
	return Step == EStep::Done && bPaid && bStowChecked && bSeat && bLeave && Swallows == 3
		&& InView >= 3 && FramesAtLip >= 6 && bUsedLip && WorstCm < 1.25 && Tilt > 15. && Tilt < 52. && SeatCm < 10.;
}
