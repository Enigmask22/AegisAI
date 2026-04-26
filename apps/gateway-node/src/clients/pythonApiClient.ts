export type PythonApiClient = {
  postJson<TRequest, TResponse>(
    path: string,
    payload: TRequest,
    headers?: Record<string, string>,
  ): Promise<TResponse>;
};

export function createPythonApiClient(baseUrl: string): PythonApiClient {
  return {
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
        throw new Error(`Python API lỗi ${response.status}: ${body}`);
      }

      return (await response.json()) as TResponse;
    },
  };
}
