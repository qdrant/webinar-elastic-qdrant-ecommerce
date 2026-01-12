"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { SearchResponse, SearchType } from "@/lib/types";
import { Search } from "lucide-react";

async function searchProducts(query: string, topK: number, searchType: SearchType): Promise<SearchResponse> {
  const response = await fetch(`/api/search?search_type=${searchType}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query, top_k: topK }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || "Search failed");
  }

  return response.json();
}

export default function Home() {
  const [query, setQuery] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [topK, setTopK] = useState(10);
  const [searchType, setSearchType] = useState<SearchType>("elasticsearch");

  const { data, isLoading, error, isFetching } = useQuery({
    queryKey: ["search", searchQuery, topK, searchType],
    queryFn: () => searchProducts(searchQuery, topK, searchType),
    enabled: searchQuery.length > 0,
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      setSearchQuery(query.trim());
    }
  };

  return (
    <div className="min-h-screen from-zinc-50 to-zinc-100 dark:from-zinc-950 dark:to-black">
      <div className="container mx-auto px-4 py-8 max-w-6xl">
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-zinc-900 dark:text-zinc-50 mb-2">
            E-commerce Search
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400">
            Hybrid search powered by Elasticsearch and Qdrant
          </p>
        </div>

        <form onSubmit={handleSearch} className="mb-8">
          <div className="flex flex-col gap-4">
            <div className="relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-zinc-400 w-5 h-5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search for products..."
                className="w-full pl-12 pr-4 py-3 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="flex flex-wrap gap-4">
              <div className="flex items-center gap-2">
                <label htmlFor="topK" className="text-sm text-zinc-600 dark:text-zinc-400">
                  Results:
                </label>
                <input
                  id="topK"
                  type="number"
                  min="1"
                  max="100"
                  value={topK}
                  onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
                  className="w-20 px-3 py-2 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="flex items-center gap-2">
                <label className="text-sm text-zinc-600 dark:text-zinc-400">Search Type:</label>
                <select
                  value={searchType}
                  onChange={(e) => setSearchType(e.target.value as SearchType)}
                  className="px-3 py-2 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="elasticsearch">Elasticsearch</option>
                  {/* <option value="elasticsearch">Elasticsearch (vector only)</option> */}
                  {/* <option value="elasticsearch">Elasticsearch (BM25 only)</option> */}
                  {/* <option value="qdrant">Qdrant (vector only)</option> */}
                  <option value="joint">Joint (ES + Qdrant)</option>
                  {/* <option value="qdrant">Meileisearch</option> */}
                </select>
              </div>

              <button
                type="submit"
                disabled={!query.trim() || isFetching}
                className="px-6 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:bg-zinc-400 disabled:cursor-not-allowed text-white font-medium transition-colors"
              >
                {isFetching ? "Searching..." : "Search"}
              </button>
            </div>
          </div>
        </form>

        {error && (
          <div className="mb-6 p-4 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
            <p className="text-red-800 dark:text-red-200">
              Error: {error instanceof Error ? error.message : "Something went wrong"}
            </p>
          </div>
        )}

        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        )}

        {data && (
          <div>
            <div className="mb-4 text-zinc-600 dark:text-zinc-400">
              Found {data.total} result{data.total !== 1 ? "s" : ""}
            </div>

            <div className="grid gap-4">
              {data.results.toReversed().map((result) => (
                <div
                  key={result.id}
                  className="p-6 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 hover:shadow-lg transition-shadow"
                >
                  <div className="flex gap-6">
                    {result.image_url && (
                      <div className="flex-shrink-0">
                        <img
                          src={result.image_url}
                          alt={result.prod_name || "Product image"}
                          className="w-32 h-32 object-cover rounded-lg border border-zinc-200 dark:border-zinc-700"
                          onError={(e) => {
                            e.currentTarget.style.display = "none";
                          }}
                        />
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-start mb-3">
                        <h3 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50">
                          {result.prod_name || "Unnamed Product"}
                        </h3>
                        <span className="text-sm text-zinc-500 dark:text-zinc-400 font-mono ml-4 flex-shrink-0">
                          Score: {result.score.toFixed(3)}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
                        {result.product_code && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Code:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.product_code}</span>
                          </div>
                        )}
                        {result.product_group_name && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Group:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.product_group_name}</span>
                          </div>
                        )}
                        {result.colour_group_name && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Color:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.colour_group_name}</span>
                          </div>
                        )}
                        {result.department_name && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Department:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.department_name}</span>
                          </div>
                        )}
                        {result.section_name && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Section:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.section_name}</span>
                          </div>
                        )}
                        {result.garment_group_name && (
                          <div>
                            <span className="text-zinc-500 dark:text-zinc-400">Garment:</span>{" "}
                            <span className="text-zinc-900 dark:text-zinc-50">{result.garment_group_name}</span>
                          </div>
                        )}
                      </div>

                      {result.detail_desc && (
                        <p className="mt-3 text-zinc-600 dark:text-zinc-400 text-sm">
                          {result.detail_desc}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {!isLoading && !data && searchQuery && (
          <div className="text-center py-12 text-zinc-500 dark:text-zinc-400">
            No results found. Try a different search query.
          </div>
        )}

        {!searchQuery && (
          <div className="text-center py-12 text-zinc-500 dark:text-zinc-400">
            Enter a search query to find products.
          </div>
        )}
      </div>
    </div>
  );
}