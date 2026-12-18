// Only the masked card material is eligible for this test. The projected
// ground and both physical grass representations have separate decisions.
#pragma once

#include "PlanetGrassWindow.h"
#include <algorithm>
#include <cmath>

namespace FieldStream
{
	// Keep in sync with the card material. Opacity reaches zero at .16.
	// Allow for axis quantisation, float offsets and up to 4 cm of root sink.
	inline constexpr double CardCutoff=.166;

	// Return the radius of a sphere within which every possible card
	// anchor is invisible. Zero means the whole page must be retained.
	inline double HiddenCardRadiusM(const planet::grass::PageRequest& Request,
		const planet::Vec3d& Eye,double RadiusM,double DriftM)
	{
		using namespace planet;
		const auto& Page=Request.page;
		const auto* Patch=Request.source.quadrants[0];
		if (!Patch || Page.level!=grass::pageLevel || Patch->node.level>=grass::pageLevel) { return 0.; }

		const unsigned Scale=1u<<(grass::pageLevel-Patch->node.level);
		if (Patch->node.face!=Page.face || Patch->node.x!=Page.x/Scale || Patch->node.y!=Page.y/Scale) { return 0.; }
		for (const auto* Owner : Request.source.quadrants) { if (Patch!=Owner) { return 0.; } }
		const unsigned N=unsigned(Patch->resolution);
		const double SideM=(kPi*.5*RadiusM)/double(1u<<grass::pageLevel);
		// PageGrid::conform fits fine meshes to a ring. Test only coarse
		// meshes, where the exact placement axis is the triangle normal.
		if (!(N>0 && N<=1024 && double(N)/Scale<.999*SideM && DriftM>=0.)) { return 0.; }
		if (Patch->vertices.size()!=size_t(N+1)*(N+1)) { return 0.; }
		// Include the cells at both boundaries, even if a jittered root
		// lands exactly on the grid line at the end of a page.
		const unsigned X=(Page.x%Scale)*N,Y=(Page.y%Scale)*N;
		const unsigned EndX=std::min(N-1,(X+N)/Scale),EndY=std::min(N-1,(Y+N)/Scale);
		const auto Delta=Eye-Patch->origin;
		const double Cos=std::sqrt(1.-CardCutoff*CardCutoff);
		double ClearM=1.e12;
		for (unsigned J=Y/Scale; J<=EndY; ++J) for (unsigned I=X/Scale; I<=EndX; ++I)
		{
			const auto* Cell=Patch->vertices.data()+J*(N+1)+I;
			const auto A=toDouble(Cell[0].offset);
			const auto B=toDouble(Cell[1].offset);
			const auto C=toDouble(Cell[N+2].offset);
			const auto D=toDouble(Cell[N+1].offset);
			const auto ToEye=Delta-A;
			const auto U=B-A,V=C-A,W=D-A;
			// A facet has constant signed distance to the eye. Any contact
			// lies in its convex hull and cannot be farther than a corner.
			const double Far2=std::max({dot(ToEye,ToEye),dot(ToEye-U,ToEye-U),
				dot(ToEye-V,ToEye-V),dot(ToEye-W,ToEye-W)});
			const auto Hidden=[&](const Vec3d& Axis)
			{
				// In the (horizontal,vertical) plane this is signed distance
				// to the threshold ray. Radius and absolute height together
				// cannot move farther than the 3D eye displacement.
				const double Area=length(Axis);
				if (!(Area>0.)) { return false; }
				const double Height=std::abs(dot(Axis,ToEye))/Area;
				const double Run=std::sqrt(std::max(0.,Far2-Height*Height));
				const double Gap=Height*Cos-Run*CardCutoff-.25;
				if (!(Gap>DriftM)) { return false; }
				ClearM=std::min(ClearM,Gap);
				return true;
			};
			if (!Hidden(cross(U,V)) || !Hidden(cross(V,W))) { return 0.; }
		}
		return ClearM;
	}

	struct FCardGuard
	{
		bool bBypass=false;
		double SafeTravelM=1.e12;

		bool Omit(const planet::grass::PageRequest& Request,const planet::Vec3d& Eye,
			double RadiusM,bool bResident)
		{
			if (bBypass) { return false; }
			// Begin loading before the eye can reach the visible cone.
			// Keep existing cards for an additional 8 m on the way out.
			const double ClearM=HiddenCardRadiusM(Request,Eye,RadiusM,bResident ? 32. : 24.);
			if (ClearM<=0.) { return false; }
			// Always leave at least 15 m when a completed plan is published.
			SafeTravelM=std::min(SafeTravelM,ClearM-15.);
			return true;
		}
	};
}
