import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ErrorAlert from "../components/ErrorAlert";

describe("ErrorAlert", () => {
  it("shows the message and calls retry", async () => {
    const retry = vi.fn();
    const user = userEvent.setup();
    render(<ErrorAlert message="Something went wrong" onRetry={retry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Something went wrong");
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(retry).toHaveBeenCalledOnce();
  });
});
