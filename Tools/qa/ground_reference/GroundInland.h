#pragma once

// This classifier reads only the worker's finished CPU arrays. Trilinear
// filtering keeps every cover channel and the two signed lean components in
// the convex hull of the bytes we inspect, including cross-mip interpolation.
namespace ground_inland
{
	enum class Kind : unsigned char { General, Inland, Lowland };

	template <typename PatchType>
	Kind classify(const PatchType& Patch)
	{
		const int Count = Patch.Vertices.Num();
		if (Patch.DeferredTexels || Patch.bMapsOnly || !Count || Patch.Weights.Num() != Count
			|| Patch.DetailMips.Num() == 0)
		{
			return Kind::General;
		}
		// DetailUp equals the normalized planet-local origin. A 1% radius
		// bound limits the change in radial up to asin(.01) radians. Include
		// skirts, transition geometry and the artist's entire height offset.
		const double Radius2 = Patch.OriginCm.SizeSquared();
		const double Alignment = Patch.DetailUp.Dot(Patch.OriginCm);
		bool bLowland = Radius2 >= 1.e12 && Alignment > 0.
			&& Alignment * Alignment > .99999999 * Radius2;
		for (int I = 0; I < Count; ++I)
		{
			const auto& W = Patch.Weights[I];
			// Even rounding down to alpha 246, bankHeightM is at least
			// 2.36 m. The widest bank ramp saturates at 2.23 m.
			if (!(W.B == 0.f && W.A >= .966f))
			{
				return Kind::General;
			}
			bLowland = bLowland && Patch.Vertices[I].SizeSquared() <= Radius2 * .0001;
		}
		if (!bLowland || Patch.DetailSize < 1 || Patch.DetailSize > 1024)
		{
			return Kind::Inland;
		}
		// Lean radius <= 21/127. Even allowing a whole additional byte
		// in each filter channel, asin(22.415/127) + asin(.01) + .0001
		// yields slopeVal below .0176. Wear exposure starts at .018,
		// strata at .034, talus at .040. Their own erosion passes remain.
		int Size = Patch.DetailSize;
		for (const auto& Mip : Patch.DetailMips)
		{
			if (Size < 1 || Mip.Num() != 4 * Size * Size)
			{
				return Kind::Inland;
			}
			for (int I = 0; I < Mip.Num(); I += 4)
			{
				const int East = int(Mip[I + 2]) - 128;
				const int North = int(Mip[I + 1]) - 128;
				if (Mip[I] || Mip[I + 3] || East * East + North * North > 21 * 21)
				{
					return Kind::Inland;
				}
			}
			Size /= 2;
		}
		return Size == 0 ? Kind::Lowland : Kind::Inland;
	}
}
