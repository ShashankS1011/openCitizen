// Game-thread-only state. No motion data is read by the patch jobs.
struct FPlanetGrove
{
	planet::grove::Ring Ring;
	TWeakObjectPtr<UTexture2D> Live;
	FLinearColor Broad=FLinearColor::Black,High=FLinearColor::Black;
	double LastUpdate=0.;

	static UMaterialInterface* Load(const TCHAR* Suffix)
	{
		const FString Package = FString(TEXT("/Game/Planet/M_PlanetGround_Arden_")) + Suffix;
		if (!FPackageName::DoesPackageExist(Package)) { return nullptr; }
		auto* M=LoadObject<UMaterialInterface>(nullptr, *(Package + TEXT(".") + FPaths::GetCleanFilename(Package)));
		FLinearColor Marker;
		UTexture* Map=nullptr;
		if (!M || !M->GetVectorParameterValue(FMaterialParameterInfo(TEXT("GroveBroad31")), Marker) || Marker.R!=-31.f
			|| !M->GetVectorParameterValue(FMaterialParameterInfo(TEXT("GroveHigh31")), Marker) || Marker.R!=-31.f
			|| !M->GetVectorParameterValue(FMaterialParameterInfo(TEXT("MeadowGrid")), Marker)
			|| !M->GetTextureParameterValue(FMaterialParameterInfo(TEXT("MeadowLive")), Map) || !Map) { return nullptr; }
		return M;
	}

	template<class TStream,class TMeshes>
	bool Measure(const TStream& Data, const TMeshes& Trees)
	{
		using EBiome=planet::ERuntimeBiomeId;
		auto Gather=[&](EBiome Id, bool bHigh, FLinearColor& Output)
		{
			const int32 Key=int32(Id);
			if (!Data.BiomeTreeMeshes.IsValidIndex(Key) || !Data.BiomeTreeWeights.IsValidIndex(Key)) { return false; }
			const auto& Pool=Data.BiomeTreeMeshes[Key];
			const auto& Weights=Data.BiomeTreeWeights[Key];
			if (Pool.Num()!=Weights.Num() || Pool.Num()!=(bHigh?12:20)) { return false; }
			double Native=0.;
			planet::grove::Area Area;
			for (int32 I=0;I<Pool.Num();++I)
			{
				const int32 Index=Pool[I];
				if (!Trees.IsValidIndex(Index) || !Data.TreeAssets.IsValidIndex(Index)) { return false; }
				auto* Mesh=Trees[Index].Get();
				if (!Mesh || !Mesh->HasValidNaniteData()) { return false; }
				if (Data.TreeAssets[Index].Kind!=planet::Timber::Standard)
				{
					Native+=Weights[I];
					continue;
				}
				if (!Mesh->GetName().Contains(TEXT("BlackAlder"))) { return false; }
				const FVector Size=Mesh->GetBoundingBox().GetSize()*.01;
				Area.add(Size.X,Size.Y,Size.Z,Weights[I]);
			}
			if (!Area.valid() || FMath::Abs(Area.total-(bHigh ? 4. : 40.))>.01
				|| FMath::Abs(Native-(bHigh ? 11.32 : 0.))>.01) { return false; }
			Output=FLinearColor(float(Area.sideM2/Area.total),float(Area.topM2/Area.total),1.f);
			return true;
		};
		FLinearColor Farm;
		if (!Gather(EBiome::Arden_RiverMeadows,false,Broad) || !Gather(EBiome::Arden_FoothillFarmland,false,Farm)
			|| !Gather(EBiome::Arden_ConiferHighlands,true,High) || !Farm.Equals(Broad,.02f)) { return false; }
		int32 Mode=0;
		if (FParse::Param(FCommandLine::Get(),TEXT("AutoQA")))
		{
			FParse::Value(FCommandLine::Get(),TEXT("ArdenGroveMask="),Mode);
		}
		Broad.B=float(FMath::Clamp(Mode,0,5));
		return true;
	}

	void Bind(UMaterialInstanceDynamic* Ground,uint64 Key) const
	{
		if (UTexture2D* Mask=Live.Get())
		{
			const auto Grid=planet::meadow::address(planet::unpackNodeId(Key),planet::grove::level);
			Ground->SetTextureParameterValue(TEXT("MeadowLive"),Mask);
			Ground->SetVectorParameterValue(TEXT("MeadowGrid"),FLinearColor(Grid.x,Grid.y,Grid.span));
			Ground->SetVectorParameterValue(TEXT("GroveBroad31"),Broad);
			Ground->SetVectorParameterValue(TEXT("GroveHigh31"),High);
		}
	}

	template<class TCommitted>
	bool Draw(uint8* Destination,const planet::Vec3d& EyeDir,const TCommitted& Cells)
	{
		const double Now=FPlatformTime::Seconds();
		Ring.begin();
		for (const auto& Entry:Cells) { Ring.mark(planet::unpackNodeId(Entry.Key)); }
		const bool bMoving=Ring.write(Destination,EyeDir,Now-LastUpdate);
		LastUpdate=Now;
		return bMoving;
	}
};
