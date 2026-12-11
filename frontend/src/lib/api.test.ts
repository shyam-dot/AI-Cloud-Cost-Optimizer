import { AxiosError, AxiosHeaders } from "axios";
import { describe, expect, it } from "vitest";

import { getApiErrorMessage } from "@/lib/api";

function makeAxiosError(detail: unknown, status = 422) {
  return new AxiosError(
    "Request failed",
    "ERR_BAD_REQUEST",
    undefined,
    undefined,
    {
      status,
      statusText: "Unprocessable Entity",
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { detail },
    }
  );
}

describe("getApiErrorMessage", () => {
  it("extracts the FastAPI 'detail' string from an axios error response", () => {
    const error = makeAxiosError("Missing required column(s): cost");
    expect(getApiErrorMessage(error)).toBe("Missing required column(s): cost");
  });

  it("falls back when the axios error has no string detail", () => {
    const error = makeAxiosError({ not: "a string" });
    expect(getApiErrorMessage(error, "fallback text")).toBe("fallback text");
  });

  it("falls back for a non-axios error (e.g. a network failure with no response)", () => {
    const error = new Error("Network Error");
    expect(getApiErrorMessage(error, "fallback text")).toBe("fallback text");
  });

  it("falls back for arbitrary non-error values", () => {
    expect(getApiErrorMessage("just a string", "fallback text")).toBe("fallback text");
    expect(getApiErrorMessage(null, "fallback text")).toBe("fallback text");
  });

  it("uses the default fallback message when none is provided", () => {
    expect(getApiErrorMessage(new Error("boom"))).toBe("Something went wrong.");
  });
});
