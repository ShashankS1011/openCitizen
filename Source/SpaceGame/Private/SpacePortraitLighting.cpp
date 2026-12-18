#include "SpaceGameMode.h"

#include "SpaceDaylight.h"
#include "SpaceMetaHuman.h"
#include "SpacePortraitResponse.h"
#include "Components/PointLightComponent.h"
#include "Engine/PointLight.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "Components/RectLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/RectLight.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Math/RotationMatrix.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	// Only the two eye slots expose both parameters. Work relative to the
	// baked parent, so transitions through doors cannot compound a tint.
	void SetAperture(AActor* Person, double Relative)
	{
		USkeletalMeshComponent* Face = SpaceMetaHuman::FindFaceComponent(Person);
		if (!Face) { return; }
		static const FName Diameter(TEXT("Pupil Dilation"));
		static const FName Iris(TEXT("Iris Color Multiply"));
		const int32 Count = Face->GetNumMaterials();
		for (int32 I = 0; I < Count; ++I)
		{
			auto* Eye = Cast<UMaterialInstanceDynamic>(Face->GetMaterial(I));
			if (!Eye || !Eye->Parent) { continue; }
			float Authored = 0.f;
			FLinearColor Colour;
			if (Eye->Parent->GetScalarParameterValue(FMaterialParameterInfo(Diameter), Authored) &&
				Authored >= .3f && Authored <= 1.55f &&
				Eye->Parent->GetVectorParameterValue(FMaterialParameterInfo(Iris), Colour))
			{
				static const bool bUseAuthored = FParse::Param(FCommandLine::Get(),TEXT("LegacyPortrait")) ||
					FParse::Param(FCommandLine::Get(), TEXT("PriorPupils"));
				const float Value = bUseAuthored ? float(Authored * Relative) :
					SpacePortraits::PupilControl(Authored, Relative);
				Eye->SetScalarParameterValue(Diameter, Value);
			}
		}
	}

	FVector CheekPosition(const AActor& Person)
	{
		const FVector Up = Person.GetActorUpVector();
		const auto* Npc = Cast<ASpaceNpc>(&Person);
		const auto* Pilot = Cast<ASpaceCharacter>(&Person);
		const auto* Mesh = Npc ? Npc->BodyMesh() : Pilot ? Pilot->GetMesh() : nullptr;
		if (Mesh && Mesh->GetSkeletalMeshAsset())
		{
			const FVector Head = Mesh->GetSocketLocation(TEXT("head"));
			if (FVector::DistSquared(Head, Person.GetActorLocation()) < 155. * 155.)
			{
				return Head + 3. * Up;
			}
		}
		return Person.GetActorLocation() + Up * (Npc && Npc->IsSeated() ? 34. : 66.);
	}
}

void ASpaceGameMode::UpdatePortraitLighting(const FVector& Eye, const FVector& ToSun,
	double Day, double Room, double DeltaSeconds, bool bTeleported)
{
	static const bool bSkip = FParse::Param(FCommandLine::Get(), TEXT("NoPortraitBounce"));
	if (bSkip) { return; }
	static const bool bEyes = !FParse::Param(FCommandLine::Get(), TEXT("NoEyeLight"));
	static const bool bUseGlint = bEyes && !FParse::Param(FCommandLine::Get(), TEXT("NoEyeGlint"));
	static const bool bLegacy = FParse::Param(FCommandLine::Get(), TEXT("LegacyPortrait"));
	static const bool bLegacyIndoor = bLegacy || FParse::Param(FCommandLine::Get(), TEXT("LegacyIndoorFill"));
	static const bool bLowGlint = !bLegacy || FParse::Param(FCommandLine::Get(), TEXT("LowEyeGlint"));
	static const bool bWideGlint = !bLegacy || FParse::Param(FCommandLine::Get(), TEXT("WideEyeGlint"));
	// Keep the diffuse contribution constant while checking corneal
	// reflections at the actual internal render resolution.
	static const float GlintGain = []()
	{
		float Gain = bLegacy ? 1.f : SpacePortraits::GlintGain;
		FParse::Value(FCommandLine::Get(),TEXT("GlintGain="),Gain);
		return FMath::Clamp(Gain,1.f,18.f);
	}();
	static const float GlintSize = []()
	{
		float Radius = bWideGlint ? SpacePortraits::GlintRadiusCm : 8.5f;
		FParse::Value(FCommandLine::Get(),TEXT("GlintRadiusCm="),Radius);
		return FMath::Clamp(Radius,5.f,38.f);
	}();

	// Prefer the person speaking. For free look, choose one visible face
	// in a small cone. Overlap the local physics broadphase only at 5 Hz.
	UWorld* World = GetWorld();
	BounceSampleTime -= DeltaSeconds;
	if (BounceSampleTime <= 0. || bTeleported || (Dialogue.Speaker.IsValid() && PortraitSubject.Get() != Dialogue.Speaker.Get()))
	{
		BounceSampleTime = .2;
		AActor* Candidate = Dialogue.Speaker.Get();
		if (!Candidate)
		{
			TArray<FOverlapResult> Nearby;
			FCollisionObjectQueryParams Types(ECC_Pawn);
			World->OverlapMultiByObjectType(Nearby, Eye, FQuat::Identity, Types, FCollisionShape::MakeSphere(520.f));
			FVector View = Eye;
			FRotator Aim = FRotator::ZeroRotator;
			if (auto* Controller = World->GetFirstPlayerController()) { Controller->GetPlayerViewPoint(View, Aim); }
			double Highest = .60;
			for (const auto& Hit : Nearby)
			{
				auto* Person = Cast<ASpaceNpc>(Hit.GetActor());
				if (!Person || Person->IsHidden() || !Person->HasAppearance()) { continue; }
				const FVector Head = CheekPosition(*Person);
				const FVector Sight = Head - View;
				const double Score = FVector::DotProduct(Sight.GetSafeNormal(), Aim.Vector()) - Sight.Size() * .00053
					+ (Person == PortraitSubject.Get() ? .034 : 0.);
				if (Score <= Highest) { continue; }
				FCollisionQueryParams Query(TEXT("NearFace"), false, Person);
				if (Walker) { Query.AddIgnoredActor(Walker); }
				if (World->LineTraceTestByChannel(View, Head, ECC_Visibility, Query)) { continue; }
				Highest = Score;
				Candidate = Person;
			}
		}
		// Only light a pilot when her face is turned towards an external
		// camera. This excludes the first-person camera and chase views.
		if (!Candidate && Walker && !Walker->IsHidden() && Walker->bThirdPerson)
		{
			const FVector ToEye = Eye - CheekPosition(*Walker);
			if (ToEye.SizeSquared() < 375. * 375. &&
				FVector::DotProduct(Walker->GetActorForwardVector(), ToEye.GetSafeNormal()) > .15)
			{
				Candidate = Walker;
			}
		}
		BounceTargetCd = 0.;
		if (Candidate && FVector::DistSquared(Eye, Candidate->GetActorLocation()) < 560. * 560.)
		{
			const FVector At = CheekPosition(*Candidate);
			const FVector Up = Candidate->GetActorUpVector();
			const FVector Front = Candidate->GetActorForwardVector();
			const FVector Side = Candidate->GetActorRightVector();
			FCollisionQueryParams Query(TEXT("NearSky"), false, Candidate);
			if (Walker) { Query.AddIgnoredActor(Walker); }
			const auto Open = [World, &At, &Query](const FVector& Direction, double Length)
			{
				return !World->LineTraceTestByChannel(At, At + Direction * Length, ECC_Visibility, Query);
			};
			// Estimate the first moment of the incoming skylight, in the
			// subject's frame. In a doorway this points out of the opening.
			const bool bSunlit = Day > .01 && Open(ToSun, 20000.);
			const double SunSide = !bLegacy && bSunlit ? Day * (1. - Room) * FVector::DotProduct(Side, ToSun) : 0.;
			FVector Moment = Front * 1.4 + Side * .59 + Up * .55;
			double SkyAccess = 0.;
			for (const double Y : {-1.9, -.60, .60, 1.9})
			{
				const FVector Direction = (Front + Side * Y + .76 * Up).GetSafeNormal();
				if (!Open(Direction, 2000.)) { continue; }
				Moment += Direction * SpacePortraits::SkyWeight(FVector::DotProduct(Side, Direction), SunSide);
				SkyAccess += .25;
			}
			const double Key = bSunlit ? SpaceDaylight::KeyOnFace(FVector::DotProduct(Front, ToSun)) : 0.;
			const double FillKey = bLegacy ? Key : SpacePortraits::SkyFillKey(Key, SkyAccess, Room, Day);
			const bool bOnDeck = Day < .01 && !StationUpAt(At).IsZero();
			// A station counter can place the host more than three metres
			// away. Keep the key from fading before the conversation starts.
			const double Near = 1. - FMath::SmoothStep(bOnDeck ? 330. : 230., 490., FVector::Dist(At, Eye));
			if (bOnDeck) { Moment += Up * .40; }
			const double LocalKey = bOnDeck ? 167. * (.68 + .32*Room) : 0.;
			static const bool bDeckMeter = !bLegacy && !FParse::Param(FCommandLine::Get(), TEXT("PriorStationMeter"))
				&& !FParse::Param(FCommandLine::Get(), TEXT("PriorDeckPortraits"));
			const double Deck = bDeckMeter && bOnDeck ? SpacePortraits::DeckGain(Room) : 1.;
			if (Deck < 1.) { Moment += (.61 * Side + .21 * Up) * (1. - Deck); }
			PortraitRoom = Room;
			PortraitSky = SkyAccess;
			PortraitKey = Key;
			BounceTargetCd = Near * Deck * (SpaceDaylight::Bounce(SkyAccess, Room, Day, FillKey) + LocalKey);
			SkyLobe = Moment.GetSafeNormal();
			if (PortraitSubject.Get() != Candidate || bTeleported)
			{
				if (bEyes && PortraitAperture != 1.) { SetAperture(PortraitSubject.Get(), 1.); }
				PortraitAperture = 1.;
				BounceCd = 0.;
				SmoothLobe = SkyLobe;
			}
			PortraitSubject = Candidate;
			if (bEyes)
			{
				static const bool bPriorAperture = bLegacy || FParse::Param(FCommandLine::Get(), TEXT("PriorAperture"));
				const double Target = SpaceDaylight::ApertureTarget(SkyAccess, Room, Day, Key,bPriorAperture);
				PortraitAperture = SpaceDaylight::AdaptAperture(PortraitAperture, Target, .2);
				SetAperture(Candidate, PortraitAperture);
			}
		}
		else if (bEyes && PortraitAperture != 1.)
		{
			SetAperture(PortraitSubject.Get(), 1.);
			PortraitAperture = 1.;
		}
	}

	AActor* Subject = PortraitSubject.Get();
	if (bTeleported || !Subject) { BounceCd = 0.; }
	if (Subject)
	{
		const double Indoor = bLegacyIndoor ? 0. : SpacePortraits::IndoorWeight(PortraitRoom, PortraitSky, Day, PortraitKey);
		SmoothIndoorFill = BounceCd < 2. ? Indoor : FMath::FInterpTo(SmoothIndoorFill, Indoor, DeltaSeconds, 5.);
		BounceCd = FMath::FInterpTo(BounceCd, BounceTargetCd, DeltaSeconds, 6.);
	}
	if (BounceCd < 2.)
	{
		if (PortraitBounce && PortraitBounce->IsVisible()) { PortraitBounce->SetVisibility(false); }
		if (PortraitGlint && PortraitGlint->IsVisible()) { PortraitGlint->SetVisibility(false); }
		return;
	}

	if (!PortraitBounce)
	{
		// AGameModeBase inherits AInfo::SetHidden(true). A light on that
		// actor registers but has no visible scene proxy.
		ARectLight* Emitter = World->SpawnActor<ARectLight>();
		if (!Emitter) { return; }
		PortraitBounce = CastChecked<URectLightComponent>(Emitter->GetLightComponent());
		PortraitBounce->SetMobility(EComponentMobility::Movable);
		PortraitBounce->SetIntensityUnits(ELightUnits::Candelas);
		PortraitBounce->SetLightingChannels(false, true, false);
		PortraitBounce->SetCastShadows(false);
		PortraitBounce->SetIndirectLightingIntensity(0.f);
		PortraitBounce->SetVolumetricScatteringIntensity(0.f);
		PortraitBounce->SetSourceWidth(150.f);
		PortraitBounce->SetSourceHeight(125.f);
		PortraitBounce->SetAttenuationRadius(268.f);
		PortraitBounce->SetSpecularScale(.47f);
	}
	const FVector At = CheekPosition(*Subject);
	SmoothLobe = FMath::VInterpTo(SmoothLobe, SkyLobe, DeltaSeconds, 4.).GetSafeNormal();
	const FVector SubjectUp = Subject->GetActorUpVector();
	FVector Broad = SmoothLobe;
	if (SmoothIndoorFill > .001)
	{
		const double Azimuth = FMath::Atan2(FVector::DotProduct(SmoothLobe, Subject->GetActorRightVector()),
			FVector::DotProduct(SmoothLobe, Subject->GetActorForwardVector()));
		Broad = FQuat(SubjectUp, SpacePortraits::IndoorYaw(Azimuth, SmoothIndoorFill)).RotateVector(SmoothLobe);
	}
	const FQuat Angles = FRotationMatrix::MakeFromXZ(-Broad, SubjectUp).ToQuat();
	PortraitBounce->SetWorldLocationAndRotation(At + 145. * Broad, Angles);
	const FLinearColor Colour = FMath::Lerp(FLinearColor(1.f, .81f, .68f), FLinearColor(.86f, .93f, 1.f), float(Day * (1. - Room)));
	// A small, brighter patch of sky (or an overhead practical on a
	// station) reflected in the cornea. Use part of the diffuse budget.
	// The source follows the opening, never the viewing camera.
	double Patch = bUseGlint ? .087 * (1. - FMath::SmoothStep(225., 365., FVector::Dist(At, Eye))) : 0.;
	if (Patch > .001 && !PortraitGlint)
	{
		if (APointLight* Glint = World->SpawnActor<APointLight>())
		{
			PortraitGlint = CastChecked<UPointLightComponent>(Glint->GetLightComponent());
			PortraitGlint->SetMobility(EComponentMobility::Movable);
			PortraitGlint->SetIntensityUnits(ELightUnits::Candelas);
			PortraitGlint->SetLightingChannels(false, true, false);
			PortraitGlint->SetCastShadows(false);
			PortraitGlint->SetIndirectLightingIntensity(0.f);
			PortraitGlint->SetVolumetricScatteringIntensity(0.f);
			PortraitGlint->SetAttenuationRadius(235.f);
			PortraitGlint->SetSourceRadius(GlintSize);
			PortraitGlint->SetDiffuseScale(1.f / GlintGain);
		}
	}
	if (Patch > .001 && PortraitGlint)
	{
		// Sample the lower edge of the same opening so the reflection
		// remains below a relaxed upper lid. Keep the opening's azimuth.
		const FVector Vertical = Subject->GetActorUpVector();
		const double Elevation = FVector::DotProduct(SmoothLobe, Vertical);
		const double Adjust = SpacePortraits::GlintElevationOffset(Elevation, bLowGlint);
		const FVector Direction = (SmoothLobe + Adjust * Vertical +
			.225 * Subject->GetActorRightVector()).GetSafeNormal();
		PortraitGlint->SetWorldLocation(At + 145. * Direction);
		PortraitGlint->SetLightColor(Colour);
		PortraitGlint->SetIntensity(float(Patch * BounceCd * GlintGain));
		if (!PortraitGlint->IsVisible()) { PortraitGlint->SetVisibility(true); }
	}
	else
	{
		Patch = 0.;
		if (PortraitGlint && PortraitGlint->IsVisible()) { PortraitGlint->SetVisibility(false); }
	}
	PortraitBounce->SetLightColor(Colour);
	static const double EnclosedGain = []()
	{
		float Scale = FParse::Param(FCommandLine::Get(),TEXT("PriorPortraitGain")) ? .68f : .205f;
		FParse::Value(FCommandLine::Get(), TEXT("IndoorFillScale="), Scale);
		return static_cast<double>(FMath::Clamp(Scale,0.f,1.f));
	}();
	const double DiffuseCd = (1.-Patch) * BounceCd * SpacePortraits::IndoorGain(SmoothIndoorFill,EnclosedGain);
	PortraitBounce->SetIntensity(static_cast<float>(DiffuseCd));
	static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("TraceExposure"));
	if (bTrace && GFrameCounter%30==0)
	{
		UE_LOG(LogTemp, Display, TEXT("[portrait-fill] %s sky=%.2f room=%.2f key=%.2f day=%.2f indoors=%.2f fill=%.1f glint=%.1f"),
			*Subject->GetName(), PortraitSky, PortraitRoom, PortraitKey, Day, SmoothIndoorFill, DiffuseCd, Patch*BounceCd*GlintGain);
	}
	if (!PortraitBounce->IsVisible()) { PortraitBounce->SetVisibility(true); }
}
