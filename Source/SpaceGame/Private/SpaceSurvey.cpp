#include "SpaceSurvey.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "PlanetBiomes.h"
#include "PlanetSizes.h"
#include "PlanetActor.h"

namespace SpaceSurvey
{
	namespace
	{
		TSharedRef<FJsonObject> SaveSite(const FSite& Site)
		{
			const TSharedRef<FJsonObject> Value = MakeShared<FJsonObject>();
			Value->SetStringField(TEXT("habitat"), Site.Biome);
			Value->SetNumberField(TEXT("body"), Site.Seed);
			Value->SetNumberField(TEXT("day"), Site.Day);
			Value->SetNumberField(TEXT("x"), Site.PositionM.X);
			Value->SetNumberField(TEXT("y"), Site.PositionM.Y);
			Value->SetNumberField(TEXT("z"), Site.PositionM.Z);
			Value->SetNumberField(TEXT("level"), Site.ElevationM);
			Value->SetNumberField(TEXT("climate"), Site.TemperatureC);
			Value->SetNumberField(TEXT("slope"), Site.Slope);
			Value->SetNumberField(TEXT("wind"), Site.WindMps);
			return Value;
		}

		/** Games kept while the worlds were smaller hold positions that would now lie far under the ground. Found here by their level,
			brought over when the land is there (FBook::OntoTheLand); until then they are kept as they were read. */
		void NoteFormerWorld(FSite& Site)
		{
			constexpr double Were[] = {640000., 380000., 510000., 210000., 260000.}, Are[] = {planet::kArdenRadiusM, planet::kKharisRadiusM,
				planet::kPelagosRadiusM, planet::kVesperRadiusM, planet::kCinderRadiusM};
			const double Level = Site.PositionM.Size() - Site.ElevationM;
			for (int32 World = 0; World < 5; ++World)
			{
				// (The ground of a dry world is built up to 2.5 km under its listed radius.)
				if (Were[World] != Are[World] && Level < Were[World] + 1000. && Level > Were[World] - 3500.) { Site.WasM = Were[World]; }
			}
		}

		/** Beside: another reading it must keep away from. */
		void BringOver(const APlanetActor& Body, FSite& Site, const FSite* Beside)
		{
			const planet::TerrainModel& Land = Body.Terrain();
			const double Radius = Land.radiusM();
			const auto Unit = [](const FVector& At) { return planet::normalized(planet::Vec3d(At.X, At.Y, At.Z)); };
			const planet::Vec3d Was = Unit(Site.PositionM), Home = Land.carried(Was), Shift = Home - Was;
			const bool bCarried = planet::dot(Shift, Shift) > 0.; // (near a settlement: its country came over as it was)
			const auto Put = [&](const planet::Vec3d& Dir)
			{
				const planet::Vec3d At = Dir * (Radius + Land.heightAt(Dir));
				return FVector(At.x, At.y, At.z);
			};
			// 0 nothing to stand on, 1 dry ground, 2 the same kind of ground as well
			const auto Worth = [&](const planet::Vec3d& Dir)
			{
				const planet::TerrainSample There = Land.sampleAt(Dir);
				if (Body.Visual().bHasWater && (There.heightM < 1. || There.underWater())) { return 0; }
				const FVector At = Put(Dir);
				if (Beside && FVector::Distance(Beside->PositionM, At) < TransectM + 1.) { return 0; }
				return Body.GetActiveBiomeIdAtWorldPos(Body.FromPlanetM(planet::Vec3d(At.X, At.Y, At.Z))) == Site.Biome ? 2 : Land.slopeDegAt(Dir) > 30. ? 0 : 1;
			};
			planet::Vec3d Best = Home;
			int32 Found = Worth(Home);
			if (Found == 1 && bCarried) { Found = 2; } // (what was read there is there still)
			const planet::Vec3d East = planet::normalized(planet::cross(FMath::Abs(Home.z) < .96 ? planet::Vec3d(0., 0., 1.) : planet::Vec3d(1., 0., 0.), Home)),
				North = planet::cross(Home, East);
			for (double Out = 200.; Found < 2 && Out < 400000.; Out *= 1.25)
			{
				for (int32 I = 0; I < 24 && Found < 2; ++I)
				{
					const double Phi = I * (UE_DOUBLE_PI / 12.) + Out * .00183, Arc = Out / Radius;
					const planet::Vec3d Dir = planet::normalized(Home * FMath::Cos(Arc) + (East * FMath::Cos(Phi) + North * FMath::Sin(Phi)) * FMath::Sin(Arc));
					if (const int32 Is = Worth(Dir); Is > Found) { Found = Is; Best = Dir; }
				}
			}
			Site.PositionM = Put(Best);
			Site.ElevationM = Land.heightAt(Best);
			Site.WasM = 0.;
			UE_LOG(LogTemp, Display, TEXT("[survey] %s of a smaller world: %s, now %s, %.1f m up"), *Site.Biome, Found == 0 ? TEXT("NO DRY GROUND FOUND")
				: Found == 1 ? TEXT("other ground near by") : bCarried ? TEXT("carried with its country") : TEXT("the same kind of ground"), *Site.Coordinates(), Site.ElevationM);
		}

		bool ReadSite(const TSharedPtr<FJsonObject>& Value, FSite& Site)
		{
			return Value && Value->TryGetStringField(TEXT("habitat"), Site.Biome)
				&& Value->TryGetNumberField(TEXT("body"), Site.Seed)
				&& Value->TryGetNumberField(TEXT("day"), Site.Day)
				&& Value->TryGetNumberField(TEXT("x"), Site.PositionM.X)
				&& Value->TryGetNumberField(TEXT("y"), Site.PositionM.Y)
				&& Value->TryGetNumberField(TEXT("z"), Site.PositionM.Z)
				&& Value->TryGetNumberField(TEXT("level"), Site.ElevationM)
				&& Value->TryGetNumberField(TEXT("climate"), Site.TemperatureC)
				&& Value->TryGetNumberField(TEXT("slope"), Site.Slope)
				&& Value->TryGetNumberField(TEXT("wind"), Site.WindMps)
				&& Site.Valid();
		}
	}

	bool FSite::Valid() const
	{
		if (Biome.IsEmpty() || Biome.Len() > 64 || Day < 0 || PositionM.ContainsNaN()
			|| PositionM.IsNearlyZero() || PositionM.Size() > 1.e9 || !FMath::IsFinite(ElevationM)
			|| !FMath::IsFinite(TemperatureC) || !FMath::IsFinite(Slope) || !FMath::IsFinite(WindMps)
			|| Slope < 0. || Slope > 90. || WindMps < 0.) { return false; }
		const auto Key = planet::BiomeRegistry::parseBiomeId(TCHAR_TO_UTF8(*Biome));
		return Key != planet::ERuntimeBiomeId::Unknown && Biome == UTF8_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(Key));
	}

	FString FSite::Region() const
	{
		FString Body, Detail;
		Biome.Split(TEXT("_"),&Body,&Detail);
		return Body.ToUpper();
	}

	FString FSite::Habitat() const
	{
		FString Body, Detail;
		Biome.Split(TEXT("_"),&Body,&Detail);
		return Detail.Replace(TEXT("_"), TEXT(" ")).ToUpper();
	}

	FString FSite::Coordinates() const
	{
		const FVector Unit = PositionM.GetSafeNormal();
		const double Lat = FMath::RadiansToDegrees(FMath::Asin(Unit.Z));
		const double Lon = FMath::RadiansToDegrees(FMath::Atan2(Unit.Y, Unit.X));
		return FString::Printf(TEXT("%.3f%s  %.3f%s"),FMath::Abs(Lat),Lat<0. ? TEXT("S"):TEXT("N"),
			FMath::Abs(Lon),Lon<0. ? TEXT("W"):TEXT("E"));
	}

	const FEntry* FBook::Find(const FSite& Site) const
	{
		return Records.FindByPredicate([&Site](const FEntry& Row)
		{
			return Row.First.Seed == Site.Seed && Row.First.Biome == Site.Biome;
		});
	}

	bool FBook::Suggest(const APlanetActor& Body, const FVector& WorldCm, int32 Day)
	{
		const auto& Model = Body.Terrain();
		const double Radius = Model.radiusM();
		const auto Origin = Body.ToPlanetM(WorldCm);
		const auto Up = planet::normalized(Origin);
		if (FMath::Abs(planet::length(Origin) - Radius - Model.heightAt(Up)) > 900.) { return false; }
		const auto East = planet::normalized(planet::cross(
			FMath::Abs(Up.z) < .96 ? planet::Vec3d(0.,0.,1.) : planet::Vec3d(1.,0.,0.), Up));
		const auto North = planet::cross(Up,East);
		// Hand the player a nearby patch away from the built-up site. Check
		// actual terrain before naming a destination. The pin must neither
		// land in water nor ask for a second reading too close to the first.
		for (const double Distance : {156.,245.,374.,560.,850.,1275.,1910.,2870.,4280.,6450.})
		{
			TOptional<FSite> Best;
			double BestGrade = 100.;
			for (int32 I = 0; I < 16; ++I)
			{
				const double Phi = I*(UE_DOUBLE_PI/8.) + Distance*.00183;
				const auto Along = East*FMath::Cos(Phi) + North*FMath::Sin(Phi);
				const auto Ray = planet::normalized(Up + Along*(Distance/Radius));
				if (Model.siteAt(Ray) > .06) { continue; }
				const auto Land = Model.sampleAt(Ray);
				if (Body.Visual().bHasWater && (Land.heightM < 1. || Land.underWater())) { continue; }
				const double Grade = Model.slopeDegAt(Ray);
				if (Grade > 12.) { continue; }
				const auto At = Ray * (Radius+Land.heightM);
				FSite Spot;
				Spot.Biome = Body.GetActiveBiomeIdAtWorldPos(Body.FromPlanetM(At));
				Spot.Seed = Model.params().seed;
				Spot.PositionM = FVector(At.x,At.y,At.z);
				Spot.Day = Day;
				Spot.ElevationM = Land.heightM;
				Spot.Slope = Grade;
				if (!Spot.Valid()) { continue; }
				const FEntry* Row = Find(Spot);
				if (Row && (Row->Second || FVector::Distance(Row->First.PositionM, Spot.PositionM) < TransectM+25.)) { continue; }
				const double Score = Grade - (Row ? 6. : 0.);
				if (Score < BestGrade)
				{
					BestGrade = Score;
					Best = MoveTemp(Spot);
				}
			}
			if (Best)
			{
				Suggested = MoveTemp(Best);
				return true;
			}
		}
		return false;
	}

	int32 FBook::Add(const FSite& Site)
	{
		if (!Site.Valid()) { return 0; }
		const bool bMatch = Suggested && Suggested->Seed == Site.Seed && Suggested->Biome == Site.Biome;
		for (FEntry& Row : Records)
		{
			if (Row.First.Seed != Site.Seed || Row.First.Biome != Site.Biome) { continue; }
			if (!IsNewReading(Row.Count(), FVector::Distance(Row.First.PositionM,Site.PositionM))) { return 0; }
			Row.Second = Site;
			if (bMatch) { Unpin(); }
			return PairPay;
		}
		FEntry& Row = Records.AddDefaulted_GetRef();
		Row.First = Site;
		if (bMatch) { Unpin(); }
		return FirstPay;
	}

	int32 FBook::Count() const
	{
		int32 Total = 0;
		for (const FEntry& Row : Records) { Total += Row.Count(); }
		return Total;
	}

	int32 FBook::Due() const
	{
		int32 Total = 0;
		for (const FEntry& Row : Records) { Total += Row.Due(); }
		return Total;
	}

	int32 FBook::File()
	{
		const int32 Payment = Due();
		for (FEntry& Row : Records) { Row.Filed = Row.Count(); }
		return Payment;
	}

	TSharedRef<FJsonObject> FBook::Save() const
	{
		const TSharedRef<FJsonObject> Document = MakeShared<FJsonObject>();
		TArray<TSharedPtr<FJsonValue>> Values;
		for (const FEntry& Row : Records)
		{
			const TSharedRef<FJsonObject> Value = SaveSite(Row.First);
			if (Row.Second) { Value->SetObjectField(TEXT("pair"), SaveSite(Row.Second.GetValue())); }
			Value->SetNumberField(TEXT("filed"), Row.Filed);
			Values.Add(MakeShared<FJsonValueObject>(Value));
		}
		Document->SetArrayField(TEXT("observations"), Values);
		if (Suggested) { Document->SetObjectField(TEXT("bearing"), SaveSite(*Suggested)); }
		return Document;
	}

	int32 FBook::OntoTheLand(const APlanetActor& Body)
	{
		int32 Moved = 0;
		for (FEntry& Row : Records)
		{
			if (Row.First.Seed != Body.Terrain().params().seed) { continue; }
			if (Row.First.WasM > 0.) { BringOver(Body, Row.First, nullptr); ++Moved; }
			if (Row.Second && Row.Second->WasM > 0.) { BringOver(Body, *Row.Second, &Row.First); ++Moved; }
		}
		return Moved;
	}

	void FBook::Load(const TSharedPtr<FJsonObject>& Object)
	{
		Records.Reset();
		Suggested.Reset();
		const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
		if (!Object || !Object->TryGetArrayField(TEXT("observations"), Values)) { return; }
		for (const auto& Value : *Values)
		{
			if (!Value || Value->Type != EJson::Object) { continue; }
			const TSharedPtr<FJsonObject> Row = Value->AsObject();
			FEntry Candidate;
			if (!ReadSite(Row,Candidate.First) || Find(Candidate.First) ||
				!Row->TryGetNumberField(TEXT("filed"), Candidate.Filed)) { continue; }
			const TSharedPtr<FJsonObject>* Pair = nullptr;
			FSite Other;
			const bool bPair = Row->TryGetObjectField(TEXT("pair"), Pair) && ReadSite(*Pair,Other);
			NoteFormerWorld(Candidate.First);
			if (bPair) { NoteFormerWorld(Other); }
			if (bPair
				&& Other.Seed == Candidate.First.Seed && Other.Biome == Candidate.First.Biome &&
				IsNewReading(1,FVector::Distance(Candidate.First.PositionM,Other.PositionM))) { Candidate.Second = Other; }
			if (Candidate.Filed >= 0 && Candidate.Filed <= Candidate.Count()) { Records.Add(MoveTemp(Candidate)); }
		}
		const TSharedPtr<FJsonObject>* Bearing = nullptr;
		FSite Mark;
		if (Object->TryGetObjectField(TEXT("bearing"), Bearing) && ReadSite(*Bearing,Mark)
			&& (NoteFormerWorld(Mark), Mark.WasM == 0.)) // (the way there is another one now: a new bearing is given instead)
		{
			const FEntry* Existing = Find(Mark);
			if (!Existing || IsNewReading(Existing->Count(),FVector::Dist(Existing->First.PositionM,Mark.PositionM)))
			{
				Suggested = MoveTemp(Mark);
			}
		}
	}
}
