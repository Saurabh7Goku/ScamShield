import type { Metadata } from "next";
import Story from "@/components/story/Story";
import "@/components/story/story.css";

export const metadata: Metadata = {
  title: "ScamShield: how it spots fake job and internship offers",
  description:
    "A scroll-through story of the fake job offer problem and how ScamShield catches it with red-flag checks and an on-device AI.",
};

export default function Landing() {
  return <Story />;
}
