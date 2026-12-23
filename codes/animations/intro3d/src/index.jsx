import React from "react";
import { Composition, registerRoot } from "remotion";
import { Intro, FPS, FRAMES } from "./Intro";

const Root = () => (
  <Composition id="Intro" component={Intro} durationInFrames={FRAMES} fps={FPS} width={1920} height={1080} />
);

registerRoot(Root);
