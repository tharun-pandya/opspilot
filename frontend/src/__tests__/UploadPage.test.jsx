import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import UploadPage from "../pages/UploadPage";
import { ConfigContext } from "../context/ConfigContext";

vi.mock("../api/client", () => ({
  uploadDocument: vi.fn().mockResolvedValue({
    order_id: "ORD-00001",
    status: "accepted",
    reasons: [],
    fields: {
      order_id: { value: "ORD-00001", raw_text: "ORD-00001", confidence: 95, issues: [] },
      customer: { value: "Aoba Manufacturing", raw_text: "Aoba Manufacturing",
        confidence: 45, issues: [] },
    },
  }),
}));

describe("UploadPage", () => {
  it("shows the accepted badge and a low confidence label", async () => {
    const user = userEvent.setup();
    render(
      <ConfigContext.Provider value={{ config: { review_threshold: 70 } }}>
        <UploadPage />
      </ConfigContext.Provider>,
    );
    const file = new File(["x"], "order.png", { type: "image/png" });
    await user.upload(screen.getByLabelText(/Choose one or more images/), file);
    await user.click(screen.getByRole("button", { name: /Upload 1 files/ }));
    expect(await screen.findByText("Accepted")).toBeInTheDocument();
    expect(screen.getByText("Low")).toBeInTheDocument();
  });
});
