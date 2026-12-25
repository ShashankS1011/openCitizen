// A look round Meridian, run by `python3 Tools/ue.py city`: the port city is there, is the
// Combine's, has its pads, its people and its market; then pictures of it from the air, from its
// plaza, inside its concourse and from its promenade, with the ship stood on its big pad.

#include "SpaceGameMode.h"

#include "SpaceOptions.h"
#include "SpacePadTest.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "PlanetActor.h"
#include "Algo/AnyOf.h"
#include "PlanetUnreal.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceTraffic.h"
#include "UnrealClient.h"
#include "RenderCore.h"
#include "RHI.h"
#include "RenderTimer.h"
#include "RHIStats.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceCity, Display, All);

namespace
{
	/**
	 * Every upper floor of an open house needs a way up: a lift, or stairs built into the house.
	 * The stairs were walked on the shapes themselves (step up to 45 cm, 1.8 m of headroom).
	 * In three kinds nobody gets up: the stairs of the market hall and of the viewing lounge
	 * end under the floor above, which has no opening, and the den has only a steep climb.
	 * They are counted, so that their number cannot grow unseen. Set it to 0 once they are cured.
	 */
	template <typename TCheck>
	void CheckUpperFloors(const FSpaceCityInteriorManifest& City, const TCheck& Check)
	{
		static const TCHAR* const Stairs[] = {
			TEXT("cdi_interior_apartment_lobby_stairs_16m"), TEXT("cdi_sawtooth_workshop_lofts_32m"),
			TEXT("cdi3_interior_walkin_apartment_block_18m"), TEXT("cdi3_interior_corner_cafe_bakery_16m"),
			TEXT("cdi2_interior_bounty_armory_guild_16m"), TEXT("cdi_interior_city_cantina_bar_16m"),
			TEXT("cdi3_interior_concord_security_precinct_20m"), TEXT("cdi3_interior_civic_data_archive_library_22m"),
			TEXT("cdi2_interior_luxury_hotel_lobby_20m"), TEXT("cdi3_elevated_tram_maglev_transfer_hub_32m"),
			TEXT("cdi2_interior_starport_customs_lounge_24m"), TEXT("cdi_interior_transit_skybridge_hall_24m"),
			TEXT("ap01_markethall"), TEXT("th01_house")};
		static const TCHAR* const Closed[] = {
			TEXT("cdi2_interior_covered_market_bazaar_24m"), TEXT("cdi3_interior_starport_observation_lounge_24m"),
			TEXT("cdi3_interior_blackmarket_smuggler_den_18m")};
		constexpr int32 KnownClosed = 30 + 16 + 105;
		int32 WithUpper = 0, NoWayUp = 0;
		TSet<FString> Unknown;
		for (const FSpaceCityBuildingInterior& House : City.Buildings)
		{
			if (!House.Rooms.ContainsByPredicate([](const FSpaceCityInteriorRoom& Room) { return Room.FloorIndex > 0; })) { continue; }
			++WithUpper;
			const auto Is = [&House](const TCHAR* Kind) { return House.ShellPartId == Kind; };
			if (House.Elevators.Num() > 0 || Algo::AnyOf(Stairs, Is)) { continue; }
			++NoWayUp;
			if (!Algo::AnyOf(Closed, Is)) { Unknown.Add(House.ShellPartId); }
		}
		Check(WithUpper > 0 && Unknown.IsEmpty() && NoWayUp <= KnownClosed,
			FString::Printf(TEXT("%d open houses have upper floors, %d of them without a way up (known: %d)%s%s"), WithUpper, NoWayUp,
				KnownClosed, Unknown.IsEmpty() ? TEXT("") : TEXT(", kinds never looked at: "), *FString::Join(Unknown.Array(), TEXT(", "))));
	}
}

void ASpaceGameMode::TickCityTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("city"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Next = [this]()
	{
		++TestPhase;
		TestClock = 0.0;
		TestPictures = 0;
		TestNote = 0;
	};
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceCity, Display, TEXT("[city] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	if (TestPhase == 0)
	{
		if (!City)
		{
			Check(false, TEXT("Meridian has been built"));
			TestPhase = 3;
			return;
		}
		const planet::TerrainModel& Terrain = Planet->Terrain();
		Check(true, FString::Printf(TEXT("Meridian stands %.1f km from the outpost"), planet::length(CityDir - OutpostDir) * Terrain.radiusM() / 1000.0));
		Check(City->Pads().Num() >= 3, FString::Printf(TEXT("it has %d pads"), City->Pads().Num()));
		Check(City->Folk().Num() >= 30, FString::Printf(TEXT("%d people are about it"), City->Folk().Num()));
		if (City->HasCityInteriorManifest())
		{
			FVector SpotAt = FVector::ZeroVector;
			FVector SpotFacing = FVector::ForwardVector;
			const bool bHasSpot = City->PlayerSpot(TEXT("scifi_grand_promenade"), SpotAt, SpotFacing)
				|| City->PlayerSpot(TEXT("capitol_plaza"), SpotAt, SpotFacing)
				|| City->PlayerSpot(TEXT("arrivals"), SpotAt, SpotFacing);
			const int32 Units = City->CityInteriors().TotalUnits;
			const int32 ElevCount = City->Elevators().Num();
			// The hundred lifts belong to the first Meridian, whose towers were entered by lift.
			// In the city of today the open houses have stairs, and its two lifts serve the rest.
			const bool bStairCity = City->CityInteriors().CityId == TEXT("meridian_next_v2");
			Check(bHasSpot && Units >= 1000 && ElevCount >= (bStairCity ? 2 : 100),
				FString::Printf(TEXT("Port Meridian interiors and lifts: %d units, %d lifts"), Units, ElevCount));
			if (bStairCity)
			{
				CheckUpperFloors(City->CityInteriors(), Check);
			}
		}
		else
		{
			// The Combine's lobby: somewhere to come in, its walk joined to the plaza's, and a way from the pad up to its gallery.
			FVector Door = FVector::ZeroVector;
			FVector Facing = FVector::ForwardVector;
			const bool bDoor = City->PlayerSpot(TEXT("combine_lobby"), Door, Facing);
			const TArray<FVector> Way = bDoor && City->Pads().Num() > 0 ? City->Route(City->Pads()[0].CentreCm, City->ToWorld(FVector(87.0, 0.0, 4.0))) : TArray<FVector>();
			double High = 0.0;
			for (const FVector& Each : Way)
			{
				High = FMath::Max(High, FVector::DotProduct(Each - City->GetActorLocation(), City->GetActorUpVector()) / 100.0);
			}
			Check(bDoor && Way.Num() > 6 && High > 3.5, FString::Printf(TEXT("the Combine's tower can be gone into: a way of %d points from pad 1 through its doors and up its stair to the gallery, %.1f m up"), Way.Num(), High));
		}
		Check(Factions.Owner(FSpaceSystem::Meridian) == ESpaceFaction::Combine && Economy.MarketAt(FSpaceSystem::Meridian) != nullptr, TEXT("it is the Combine's, and has a market"));
		const FSpacePerson* Head = Factions.Leader(FSpaceSystem::Meridian);
		Check(Head != nullptr, FString::Printf(TEXT("%s leads it"), Head ? *Head->Name : TEXT("nobody")));
		// The ship on its big pad, and the pilot on the promenade below it.
		if (City->Pads().Num() > 0)
		{
			Ship->ParkOnPad(Planet, City->Pads()[0]);
		}
		FVector At = City->ToWorld(FVector(-45.0, 6.0, 1.5));
		FVector FaceDir = City->ToWorldDirection(FVector(1.0, 0.0, 0.0));
		if (City->HasCityInteriorManifest())
		{
			FVector SpotAt = FVector::ZeroVector;
			FVector SpotFacing = FVector::ForwardVector;
			if (City->PlayerSpot(TEXT("scifi_grand_promenade"), SpotAt, SpotFacing)
				|| City->PlayerSpot(TEXT("arrivals"), SpotAt, SpotFacing))
			{
				At = SpotAt + City->GetActorUpVector() * 140.0;
				FaceDir = SpotFacing;
			}
		}
		Walker->Place(Planet, planet::normalized(PlanetUnreal::ToPlanetPosition(At)), planet::normalized(PlanetUnreal::ToPlanetPosition(FaceDir * 100.0)));
		Next();
	}
	else if (TestPhase == 1)
	{
		// The ground and the city about them take a moment to come in.
		if (T > 14.0)
		{
			Check(Walker->bGroundFound, FString::Printf(TEXT("the pilot stands in the city, %.1f m from its middle"), FVector::Dist(Walker->GetActorLocation(), City->GetActorLocation()) / 100.0));
			Check(Ship->IsLanded(), TEXT("the ship stands on pad 1"));
			Check(DockedPlace() == FSpaceSystem::Meridian, TEXT("standing there, she is in port at Meridian (its services are open to her)"));
			Next();
			TestLow = 0.0;
			if (SpacePadTest::Asked()) { TestPhase = 90; }
		}
	}
	else if (TestPhase == 90)
	{
		// -CityLanding: the player's own ship off the pad and down on it again, instead of the look round.
		if (SpacePadTest::Tick({Planet, City, Ship, Walker, Camera, ShotDir, Check}, DeltaSeconds)) { return; }
		Next();
	}
	else if (TestPhase == 2)
	{
		struct FView
		{
			const TCHAR* Name;
			FVector From;
			FVector At;
			float Fov;
		};
		// (Meridian's own metres: forward is north, right is east; the port is on the south side.)
		static const FView LegacyViews[] = {
			{TEXT("1_approach"), FVector(-340.0, -70.0, 115.0), FVector(20.0, 0.0, 55.0), 60.f},
			{TEXT("2_port"), FVector(-150.0, 62.0, 16.0), FVector(-40.0, -10.0, 22.0), 70.f},
			{TEXT("3_promenade"), FVector(-49.0, 22.0, 1.75), FVector(-97.0, 0.0, 7.0), 75.f},
			{TEXT("4_concourse"), FVector(-36.5, 0.0, 1.75), FVector(-14.0, -5.0, 4.0), 80.f},
			{TEXT("5_plaza"), FVector(-9.0, 2.0, 1.75), FVector(70.0, 0.0, 75.0), 80.f},
			{TEXT("6_plaza_back"), FVector(44.0, -22.0, 2.2), FVector(-20.0, 8.0, 9.0), 75.f},
			{TEXT("7_street"), FVector(20.0, -44.0, 1.75), FVector(120.0, -52.0, 40.0), 75.f},
			{TEXT("8_from_north"), FVector(250.0, 200.0, 150.0), FVector(0.0, 0.0, 45.0), 55.f},
			// The Combine's own tower, which can be gone into: from the plaza, inside its doors, and from its gallery.
			{TEXT("9_lobby_door"), FVector(46.0, -9.0, 1.75), FVector(78.0, 0.0, 5.0), 75.f},
			{TEXT("10_lobby"), FVector(65.5, 1.5, 1.75), FVector(84.0, -1.0, 4.4), 85.f},
			{TEXT("11_lobby_gallery"), FVector(86.5, 6.0, 5.75), FVector(66.0, -4.0, 1.5), 85.f},
		};
		static const FView MeridianV2Views[] = {
			{TEXT("1_approach"), FVector(-440.0, 60.0, 145.0), FVector(20.0, 340.0, 42.0), 58.f},
			{TEXT("2_port"), FVector(-345.0, 210.0, 18.0), FVector(-275.0, 260.0, 12.0), 64.f},
			{TEXT("3_promenade"), FVector(313.0, 370.3, 5.15), FVector(120.0, 360.0, 36.0), 64.f},
			{TEXT("4_plaza"), FVector(28.0, 308.0, 5.2), FVector(0.0, 430.0, 68.0), 64.f},
		};
		// Today's town: from over the sea, over pad 1, and through the eyes of somebody at two of the places where a player arrives.
		static const FView NextViews[] = {
			{TEXT("1_approach"), FVector(-440.0, -600.0, 220.0), FVector(100.0, 500.0, 60.0), 58.f},
			{TEXT("2_port"), FVector(150.0, 120.0, 26.0), FVector(213.0, 214.0, 8.0), 64.f},
			{TEXT("3_promenade"), FVector(195.7, 246.8, 8.0), FVector(151.1, 269.4, 11.0), 72.f},
			{TEXT("4_plaza"), FVector(206.8, 274.1, 6.6), FVector(160.5, 292.5, 12.0), 72.f},
		};
		const bool bNext = City->SiteName() == TEXT("meridian_next_v2");
		const bool bIsV2City = City->HasCityInteriorManifest();
		const FView* ActiveViews = bNext ? NextViews : bIsV2City ? MeridianV2Views : LegacyViews;
		const int32 ActiveViewCount = bNext ? UE_ARRAY_COUNT(NextViews) : bIsV2City ? UE_ARRAY_COUNT(MeridianV2Views) : UE_ARRAY_COUNT(LegacyViews);
		const int32 Index = FMath::FloorToInt32(T / 3.2);
		// (How fast it all draws, people and towers together: counted over the whole look round.)
		TestLow += DeltaSeconds;
		++TestNote;
		// And where the time goes in each view: the game's own work, the renderer's, and the graphics card's.
		static double GameMs = 0.0;
		static double DrawMs = 0.0;
		static double CardMs = 0.0;
		static double Calls = 0.0;
		static double Triangles = 0.0;
		static int32 Frames = 0;
		static int32 Shown = -1;
		if (Shown != Index && Frames > 0)
		{
			UE_LOG(LogSpaceCity, Display, TEXT("[city]   view %d: %.0f frames a second; game %.1f ms, draw %.1f ms, graphics card %.1f ms; %.0f draw calls, %.2f million triangles"), Shown + 1,
				Frames / FMath::Max(TestClock - TestLogAt, 0.001), GameMs / Frames, DrawMs / Frames, CardMs / Frames, Calls / Frames, Triangles / Frames * 1.0e-6);
		}
		if (Shown != Index)
		{
			Shown = Index;
			GameMs = DrawMs = CardMs = Calls = Triangles = 0.0;
			Frames = 0;
			TestLogAt = TestClock;
		}
		GameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
		DrawMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		CardMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		Calls += GNumDrawCallsRHI[0];
		Triangles += GNumPrimitivesDrawnRHI[0];
		++Frames;
		if (Index >= ActiveViewCount)
		{
			Check(TestNote > 0, FString::Printf(TEXT("the look round drew at %.0f frames a second on average (%d frames in %.0f s)"), TestNote / FMath::Max(TestLow, 0.001), TestNote, TestLow));
			Player->SetViewTarget(Walker);
			Next();
			TestNote = -1;
		}
		else
		{
			const FView& View = ActiveViews[Index];
			const FVector From = City->ToWorld(View.From);
			Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(City->ToWorld(View.At) - From, City->GetActorUpVector()).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
			Player->SetViewTarget(Camera);
			static int32 Profiled = -1;
			if (Profiled != Index && T >= Index * 3.2 + 1.6 && FParse::Param(FCommandLine::Get(), TEXT("CityProfile")))
			{
				// (Where one frame's time goes, pass by pass on the graphics card and call by call on the renderer.)
				Profiled = Index;
				UE_LOG(LogSpaceCity, Display, TEXT("[city] profile of view %d follows"), Index + 1);
				GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
				GEngine->Exec(GetWorld(), TEXT("stat dumpframe -ms=0.25"));
			}
			if (TestPictures == Index && T >= Index * 3.2 + 2.4)
			{
				const FString File = ShotDir / FString::Printf(TEXT("city_%s.png"), View.Name);
				IFileManager::Get().Delete(*File, false, true, true);
				FScreenshotRequest::RequestScreenshot(File, false, false);
				++TestPictures;
			}
		}
	}
	else if (TestPhase == 3 && !FParse::Param(FCommandLine::Get(), TEXT("CityPerf")) && TestNote < 100)
	{
		// Another ship calls at the port: in from its approach, down on a pad the player's ship is not on, and there it stands.
		if (TestNote <= 0)
		{
			Check(CallVisitorTo(City) && Visitor != nullptr, TEXT("another ship is called in to the port"));
			TestNote = 1;
			TestClock = 0.0;
		}
		else if (Visitor)
		{
			// (Watched from beside the pad it is making for.)
			const FVector Pad = Visitor->Pad().CentreCm;
			const FVector Out = City->GetActorUpVector();
			const FVector From = Pad + (City->GetActorLocation() - Pad).GetSafeNormal() * 5200.0 + Out * 900.0;
			Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Visitor->GetActorLocation() - From, Out).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(62.f);
			Player->SetViewTarget(Camera);
			if (TestNote == 1 && T > 9.0)
			{
				const FString File = ShotDir / TEXT("city_9_visitor_coming.png");
				IFileManager::Get().Delete(*File, false, true, true);
				FScreenshotRequest::RequestScreenshot(File, false, false);
				TestNote = 2;
			}
			if (Visitor->IsDown() || T > 120.0)
			{
				Check(Visitor->IsDown() && FVector::Dist(Ship->GetActorLocation(), Visitor->GetActorLocation()) > 3000.0,
					FString::Printf(TEXT("the %s set down on %s in %.0f s, clear of the player's ship"), *Visitor->Name(), *Visitor->Pad().Name, T));
				TestNote = 100;
				TestClock = 0.0;
			}
		}
		else
		{
			TestNote = 100;
		}
	}
	else if (TestPhase == 3 && !FParse::Param(FCommandLine::Get(), TEXT("CityPerf")) && TestNote == 100)
	{
		if (T > 1.5 && TestPictures < 100)
		{
			const FString File = ShotDir / TEXT("city_9b_visitor_down.png");
			IFileManager::Get().Delete(*File, false, true, true);
			FScreenshotRequest::RequestScreenshot(File, false, false);
			TestPictures = 100;
		}
		if (T > 3.0)
		{
			Player->SetViewTarget(Walker);
			Next();
		}
	}
	else if (TestPhase == 3 && FParse::Param(FCommandLine::Get(), TEXT("CityPerf")))
	{
		// (-CityPerf) What costs what: the same view drawn with one thing after another switched off, and the frame time of each.
		struct FTrial
		{
			const TCHAR* Name;
			const TCHAR* On;
			const TCHAR* Off;
		};
		static const FTrial Trials[] = {
			{TEXT("as it is"), TEXT(""), TEXT("")},
			{TEXT("Low lighting"), TEXT("detail 0"), TEXT("restore picture")},
			{TEXT("Low lighting at half size"), TEXT("detail 0 50"), TEXT("restore picture")},
			{TEXT("High lighting"), TEXT("detail 2"), TEXT("restore picture")},
			{TEXT("no clouds"), TEXT("r.VolumetricCloud 0"), TEXT("r.VolumetricCloud 1")},
			{TEXT("no shadows"), TEXT("r.ShadowQuality 0"), TEXT("r.ShadowQuality 5")},
			{TEXT("shadow maps, not virtual ones"), TEXT("r.Shadow.Virtual.Enable 0"), TEXT("r.Shadow.Virtual.Enable 1")},
			{TEXT("no Lumen lighting"), TEXT("r.DynamicGlobalIlluminationMethod 0"), TEXT("r.DynamicGlobalIlluminationMethod 1")},
			{TEXT("no Lumen reflections"), TEXT("r.ReflectionMethod 0"), TEXT("r.ReflectionMethod 1")},
			{TEXT("no glass"), TEXT("showflag.Translucency 0"), TEXT("showflag.Translucency 1")},
			{TEXT("no lamps"), TEXT("lamps"), TEXT("lamps")},
			{TEXT("no people"), TEXT("people"), TEXT("people")},
			{TEXT("no city"), TEXT("city"), TEXT("city")},
			{TEXT("no ground"), TEXT("ground"), TEXT("ground")},
			{TEXT("ship's dash displays not drawn"), TEXT("displays"), TEXT("displays")},
			{TEXT("Half resolution"), TEXT("half size"), TEXT("restore picture")},
			{TEXT("plain smoothing instead of TSR"), TEXT("r.AntiAliasingMethod 2"), TEXT("r.AntiAliasingMethod 4")},
		};
		const auto Set = [this](const TCHAR* What, const bool bOff)
		{
			const FString Command = What;
			if (Command == TEXT("lamps"))
			{
				TArray<UPointLightComponent*> Lights;
				City->GetComponents(Lights);
				for (UPointLightComponent* Each : Lights)
				{
					Each->SetVisibility(!bOff);
				}
			}
			else if (Command == TEXT("people"))
			{
				for (AActor* Each : City->Folk())
				{
					Each->SetActorHiddenInGame(bOff);
				}
			}
			else if (Command == TEXT("ground"))
			{
				Planet->SetActorHiddenInGame(bOff);
			}
			else if (Command == TEXT("displays"))
			{
				Ship->bHoldDisplays = bOff;
			}
			else if (Command == TEXT("city"))
			{
				City->SetActorHiddenInGame(bOff);
			}
			else if (Command.StartsWith(TEXT("detail")) || Command == TEXT("half size") || Command == TEXT("restore picture"))
			{
				// Each trial starts from the actual customer settings. A console
				// override here would also lock out later menu changes.
				static TOptional<FIntPoint> Previous;
				FSpaceOptions& Options = FSpaceOptions::Get();
				if (Command == TEXT("restore picture"))
				{
					if (!Previous) { return; }
					Options.Detail = Previous->X;
					Options.RenderScale = Previous->Y;
					Previous.Reset();
				}
				else
				{
					Previous.Emplace(Options.Detail, Options.RenderScale);
					if (Command == TEXT("half size"))
					{
						Options.RenderScale = 50;
					}
					else
					{
						TArray<FString> Words;
						Command.ParseIntoArrayWS(Words);
						if (Words.Num() > 1) { Options.Detail = FCString::Atoi(*Words[1]); }
						if (Words.Num() > 2) { Options.RenderScale = FCString::Atoi(*Words[2]); }
					}
				}
				Options.Apply();
			}
			else if (!Command.IsEmpty())
			{
				GEngine->Exec(GetWorld(), *Command);
			}
		};
		static double Sum = 0.0;
		static int32 Count = 0;
		const int32 Trial = FMath::FloorToInt32(T / 5.0);
		const FVector From = City->ToWorld(FVector(-36.5, 0.0, 1.75));
		Camera->SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(City->ToWorld(FVector(-14.0, -5.0, 4.0)) - From, City->GetActorUpVector()).Rotator());
		Player->SetViewTarget(Camera);
		if (Trial != TestNote)
		{
			if (TestNote >= 0 && TestNote < UE_ARRAY_COUNT(Trials) && Count > 0)
			{
				UE_LOG(LogSpaceCity, Display, TEXT("[city]   %s: %.1f ms on the graphics card, %.0f frames a second, %d draw calls, %.2f million triangles"), Trials[TestNote].Name, Sum / Count, TestPictures / 2.0,
					GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0] * 1.0e-6);
			}
			if (TestNote >= 0 && TestNote < UE_ARRAY_COUNT(Trials))
			{
				Set(Trials[TestNote].Off, false);
			}
			TestNote = Trial;
			Sum = 0.0;
			Count = 0;
			TestPictures = 0;
			if (Trial < UE_ARRAY_COUNT(Trials))
			{
				Set(Trials[Trial].On, true);
			}
			else
			{
				Player->SetViewTarget(Walker);
				Next();
			}
		}
		else if (T - Trial * 5.0 > 3.0)
		{
			// (Two seconds to settle after the change, then two measured.)
			Sum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
			++Count;
			++TestPictures;
		}
	}
	else
	{
		UE_LOG(LogSpaceCity, Display, TEXT("[city] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceCity, Display, TEXT("[city] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Walker->Script = ASpaceCharacter::FCommands();
}
