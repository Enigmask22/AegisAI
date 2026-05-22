export type PythonApiClient = {
  baseUrl: string;
  postJson<TRequest, TResponse>(
    path: string,
    payload: TRequest,
    headers?: Record<string, string>,
  ): Promise<TResponse>;
  getJson<TResponse>(path: string, headers?: Record<string, string>): Promise<TResponse>;
  deleteJson<TResponse>(path: string, headers?: Record<string, string>): Promise<TResponse>;
};

export function createPythonApiClient(baseUrl: string): PythonApiClient {
  return {
    baseUrl,
    async postJson<TRequest, TResponse>(
      path: string,
      payload: TRequest,
      headers?: Record<string, string>,
    ): Promise<TResponse> {
      const response = await fetch(`${baseUrl}${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(headers ?? {}),
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const body = await response.text();
        throw new Error(`Python API error ${response.status}: ${body}`);
      }

      return (await response.json()) as TResponse;
    },

    async getJson<TResponse>(path: string, headers?: Record<string, string>): Promise<TResponse> {
      const response = await fetch(`${baseUrl}${path}`, { headers: headers ?? {} });
      if (!response.ok) {
        const body = await response.text();
        throw new Error(`Python API error ${response.status}: ${body}`);
      }
      return (await response.json()) as TResponse;
    },

    async deleteJson<TResponse>(path: string, headers?: Record<string, string>): Promise<TResponse> {
      const response = await fetch(`${baseUrl}${path}`, {
        method: "DELETE",
        headers: headers ?? {},
      });
      if (!response.ok) {
        const body = await response.text();
        throw new Error(`Python API error ${response.status}: ${body}`);
      }
      return (await response.json()) as TResponse;
    },
  };
}
