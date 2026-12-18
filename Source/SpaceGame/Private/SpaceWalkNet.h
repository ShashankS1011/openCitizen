// One immutable index per settlement. All distances are in world centimetres.
// Sites can stand on any face of a planet, so both the nearest-neighbour
// index and the path heuristic use the full 3D position, including stairs.
#pragma once

#include "PlanetTypes.h"

#include <algorithm>
#include <limits>
#include <queue>
#include <vector>

struct FSpaceWalkNet
{
	using FPoint = planet::Vec3d;
	struct FPath
	{
		std::vector<int> Nodes;
		double Length = 0.;
		int Expanded = 0;
	};

	template<typename Location, typename Neighbours>
	void Build(int Count, Location At, Neighbours Edges)
	{
		Stops.clear();
		Stops.resize(Count);
		Roads.clear();
		Roads.reserve(Count*3);
		std::vector<int> Connected;
		Connected.reserve(Count);
		for (int I = 0; I < Count; ++I) { Stops[I].Point = At(I); }
		for (int I = 0; I < Count; ++I)
		{
			auto& Stop = Stops[I];
			Stop.Begin = static_cast<int>(Roads.size());
			for (const int To : Edges(I))
			{
				if (To < 0 || To >= Count || To == I) { continue; }
				Roads.push_back({To, Distance(Stop.Point, Stops[To].Point)});
			}
			Stop.End = static_cast<int>(Roads.size());
			if (Stop.End != Stop.Begin) { Connected.push_back(I); }
		}
		Root = Split(Connected, 0, static_cast<int>(Connected.size()));
		// Every authored link is undirected. Label islands once, so a
		// request across a closed deck can fail without exploring a city.
		std::vector<int> Queue;
		for (const int I : Connected)
		{
			if (Stops[I].Island >= 0) { continue; }
			Queue.push_back(I);
			Stops[I].Island = I;
			while (!Queue.empty())
			{
				const auto& Stop = Stops[Queue.back()];
				Queue.pop_back();
				for (int J = Stop.Begin; J < Stop.End; ++J)
				{
					const int Next = Roads[J].To;
					if (Stops[Next].Island >= 0) { continue; }
					Stops[Next].Island = I;
					Queue.push_back(Next);
				}
			}
		}
	}

	bool Connected(int I) const
	{
		return I >= 0 && I < static_cast<int>(Stops.size()) && Stops[I].Island >= 0;
	}

	bool SameIsland(int I, int J) const
	{
		return Connected(I) && Connected(J) && Stops[I].Island == Stops[J].Island;
	}

	int Closest(FPoint At) const
	{
		FHit Hit{std::numeric_limits<double>::max(), -1};
		Nearest(Root, At, Hit);
		return Hit.Index;
	}

	std::vector<int> Nearby(FPoint At, int Limit, double Radius) const
	{
		if (Limit <= 0 || Radius < 0.) { return {}; }
		std::vector<FHit> Hits;
		Hits.reserve(Limit + 1);
		FindNear(Root, At, Radius*Radius, Limit, Hits);
		std::vector<int> Out;
		Out.reserve(Hits.size());
		for (const auto& Hit : Hits) { Out.push_back(Hit.Index); }
		return Out;
	}

	// For short searches on large sites the search arrays retain capacity.
	// Each caller supplies a scratch object, so workers can query the same
	// read-only graph independently. Stamp only nodes actually visited.
	struct FSearch
	{
		struct FVisit
		{
			unsigned int Stamp = 0;
			int Via = -1;
			double Cost = 0.;
		};
		struct FOpen
		{
			double Estimate, Cost;
			int Stop;
			bool operator<(const FOpen& R) const
			{
				if (Estimate != R.Estimate) { return Estimate > R.Estimate; }
				return Cost != R.Cost ? Cost < R.Cost : Stop > R.Stop;
			}
		};
		std::vector<FVisit> Visits;
		std::vector<FOpen> Heap;
		unsigned int Stamp = 0;
	};

	// With multiple walkable start and finish points the two connecting
	// legs count towards cost. The straight-line estimate is consistent
	// with every graph edge, including coincident stops on separate walks.
	FPath Route(FPoint From, FPoint To, const std::vector<int>& Start, const std::vector<int>& End,
		FSearch& Work) const
	{
		FPath Result;
		if (Start.empty() || End.empty()) { return Result; }
		if (++Work.Stamp == 0)
		{
			Work.Visits.clear();
			++Work.Stamp;
		}
		Work.Heap.clear();
		Work.Visits.resize(Stops.size());
		const auto Offer = [&](int Stop, double Cost, int Via)
		{
			auto& V = Work.Visits[Stop];
			if (V.Stamp == Work.Stamp && Cost >= V.Cost) { return; }
			V = {Work.Stamp, Via, Cost};
			Work.Heap.push_back({Cost + Distance(Stops[Stop].Point, To), Cost, Stop});
			std::push_heap(Work.Heap.begin(), Work.Heap.end());
		};
		for (const int Begin : Start)
		{
			if (!Connected(Begin)) { continue; }
			for (const int Goal : End)
			{
				if (SameIsland(Begin, Goal))
				{
					Offer(Begin, Distance(From, Stops[Begin].Point), -1);
					break;
				}
			}
		}
		while (!Work.Heap.empty())
		{
			std::pop_heap(Work.Heap.begin(), Work.Heap.end());
			const auto Head = Work.Heap.back();
			Work.Heap.pop_back();
			if (Work.Visits[Head.Stop].Cost < Head.Cost) { continue; }
			++Result.Expanded;
			if (std::find(End.begin(), End.end(), Head.Stop) != End.end())
			{
				for (int I = Head.Stop; I != -1; I = Work.Visits[I].Via) { Result.Nodes.push_back(I); }
				std::reverse(Result.Nodes.begin(), Result.Nodes.end());
				Result.Length = Head.Estimate;
				break;
			}
			const auto& Here = Stops[Head.Stop];
			for (int J = Here.Begin; J < Here.End; ++J)
			{
				const auto& Link = Roads[J];
				Offer(Link.To, Head.Cost + Link.Length, Head.Stop);
			}
		}
		return Result;
	}

private:
	struct FStop
	{
		FPoint Point;
		int Begin = 0, End = 0, Island = -1;
		int Axis = 0, Low = -1, High = -1;
	};
	struct FRoad { int To; double Length; };
	struct FHit
	{
		double Squared;
		int Index;
		bool operator<(const FHit& R) const
		{
			return Squared != R.Squared ? Squared < R.Squared : Index < R.Index;
		}
	};
	std::vector<FStop> Stops;
	std::vector<FRoad> Roads;
	int Root = -1;
	static double Distance(FPoint A, FPoint B) { return planet::length(A-B); }
	static double Coord(FPoint V, int Axis) { return Axis == 0 ? V.x : (Axis == 1 ? V.y : V.z); }

	int Split(std::vector<int>& Order, int First, int End)
	{
		if (First >= End) { return -1; }
		FPoint Lo = Stops[Order[First]].Point;
		FPoint Hi = Lo;
		for (int I = First+1; I < End; ++I)
		{
			const auto& P = Stops[Order[I]].Point;
			Lo = {std::min(Lo.x,P.x), std::min(Lo.y,P.y), std::min(Lo.z,P.z)};
			Hi = {std::max(Hi.x,P.x), std::max(Hi.y,P.y), std::max(Hi.z,P.z)};
		}
		const FPoint Width = Hi - Lo;
		const int D = Width.z > std::max(Width.x, Width.y) ? 2 : (Width.x > Width.y ? 0 : 1);
		const int Mid = First + (End-First)/2;
		std::nth_element(Order.begin()+First, Order.begin()+Mid, Order.begin()+End, [&](int L, int R)
		{
			const double A = Coord(Stops[L].Point,D), B = Coord(Stops[R].Point,D);
			return A != B ? A < B : L < R;
		});
		const int Id = Order[Mid];
		Stops[Id].Axis = D;
		Stops[Id].Low = Split(Order, First, Mid);
		Stops[Id].High = Split(Order, Mid+1, End);
		return Id;
	}

	void Nearest(int I, FPoint At, FHit& Best) const
	{
		if (I == -1) { return; }
		const auto& Stop = Stops[I];
		const FPoint V = At - Stop.Point;
		Best = std::min(Best, FHit{planet::dot(V,V), I});
		const double Side = Coord(V, Stop.Axis);
		Nearest(Side < 0. ? Stop.Low : Stop.High, At, Best);
		if (Side*Side <= Best.Squared) { Nearest(Side < 0. ? Stop.High : Stop.Low, At, Best); }
	}

	void FindNear(int I, FPoint At, double RadiusSq, int Limit, std::vector<FHit>& Hits) const
	{
		if (I == -1) { return; }
		const auto& Stop = Stops[I];
		const FPoint V = At - Stop.Point;
		const FHit Candidate{planet::dot(V,V), I};
		if (Candidate.Squared <= RadiusSq)
		{
			Hits.insert(std::lower_bound(Hits.begin(), Hits.end(), Candidate), Candidate);
			if (static_cast<int>(Hits.size()) > Limit) { Hits.pop_back(); }
		}
		const double Side = Coord(V, Stop.Axis);
		FindNear(Side < 0. ? Stop.Low : Stop.High, At, RadiusSq, Limit, Hits);
		if (static_cast<int>(Hits.size()) == Limit) { RadiusSq = Hits.back().Squared; }
		if (Side*Side <= RadiusSq) { FindNear(Side < 0. ? Stop.High : Stop.Low, At, RadiusSq, Limit, Hits); }
	}
};
