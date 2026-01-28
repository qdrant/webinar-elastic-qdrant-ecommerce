import { NextRequest, NextResponse } from "next/server";
import { SearchRequest, SearchResponse, SearchType } from "@/lib/types";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

export async function POST(request: NextRequest) {
  try {
    const body: SearchRequest = await request.json();
    const searchParams = request.nextUrl.searchParams;
    const searchType: SearchType = (searchParams.get("search_type") as SearchType) || "elasticsearch";

    // Validate search type
    if (!["elasticsearch", "joint", "qdrant"].includes(searchType)) {
      return NextResponse.json(
        { error: "Invalid search type. Must be 'elasticsearch', 'joint', or 'qdrant'" },
        { status: 400 }
      );
    }

    // Make request to backend
    const backendUrl = `${BACKEND_URL}/search?search_type=${searchType}`;
    const response = await fetch(backendUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: "Unknown error" }));
      return NextResponse.json(
        { error: errorData.detail || "Search request failed" },
        { status: response.status }
      );
    }

    const data: SearchResponse = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("Search API error:", error);
    return NextResponse.json(
      { error: "Internal server error" },
      { status: 500 }
    );
  }
}