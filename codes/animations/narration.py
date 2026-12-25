"""Lines of the explainer clips: writes the .srt files and the voice-over MP3s.

    python narration.py                              en-GB-RyanNeural
    python narration.py --voice en-GB-SoniaNeural
    python narration.py --srt-only                   no internet needed
"""
import argparse
import asyncio
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOT = 5  # seconds per line
VOICE = "en-GB-RyanNeural"
HOOK = "This aircon looks fine. But is it behaving normally?"
DOT = "Every 10 seconds of readings becomes one dot."
HEALTHY = "The model only ever learns from healthy units."
CHECK = "Unusual enough to cross the line? Check that unit."
ODD = "One person here is not like the others."
CLIPS = {
    "isolation_forest_data": [
        HOOK, DOT, HEALTHY,
        "It keeps slicing the dots apart at random.",
        "A dot that gets alone quickly is unusual.",
        CHECK,
    ],
    "isolation_forest_analogy": [
        ODD,
        "Think of each classmate as one dot.",
        "Ask random yes-or-no questions.",
        "After each one, the group gets smaller.",
        "The unusual one ends up alone first.",
        "Our aircon readings are sorted the same way.",
    ],
    "one_class_svm_data": [
        HOOK, DOT, HEALTHY,
        "It draws a boundary around the healthy dots.",
        "A dot far outside that boundary is unusual.",
        CHECK,
    ],
    "one_class_svm_analogy": [
        ODD,
        "Picture where each one stands in the yard.",
        "Stretch a rope around where most of them are.",
        "It bends to fit the crowd, leaving a few outside.",
        "Far outside the rope? That one is unusual.",
        "Our aircon readings are roped in the same way.",
    ],
    "gmm_data": [
        HOOK, DOT, HEALTHY,
        "It describes the healthy dots as soft clouds.",
        "A dot where the clouds are thin is unusual.",
        CHECK,
    ],
    "gmm_analogy": [
        ODD,
        "Picture where each one sits in the canteen.",
        "Friends sit in a few usual groups.",
        "We note where each group usually is.",
        "Someone far from every group is unusual.",
        "Our aircon readings are grouped the same way.",
    ],
    "autoencoder_data": [
        HOOK,
        "Every 10 seconds of readings becomes 20 numbers.",
        HEALTHY,
        "It squeezes them down, then rebuilds them.",
        "A bad rebuild means the reading is unusual.",
        CHECK,
    ],
    "autoencoder_analogy": [
        "Can an artist redraw someone from a few notes?",
        "The artist practises only on the usual classmates.",
        "Each face is squeezed into a few short notes.",
        "Then it is drawn again from those notes alone.",
        "The unusual one comes out wrong.",
        "Our aircon readings are redrawn the same way.",
    ],
    "readings_to_numbers": [
        "How do raw sensor readings become numbers?",
        "We record one trial of 60 seconds.",
        "We cut it into six windows of 10 seconds.",
        "Each window is summarised, sensor group by group.",
        "That gives 20 numbers for every window.",
        "Each window is scored. The trial takes the middle.",
    ],
    "leave_one_unit_out": [
        "Where should the alarm line go?",
        "Easy idea: score the units the model learned from.",
        "But it knows them, so those scores look too good.",
        "So hide one unit, and train on the other 19.",
        "Score the hidden unit. Then hide the next one.",
        "After 20 turns, every score is from an unseen unit.",
        "The line sits at the 95th percentile of those scores.",
        "Counting false alarms has one more catch.",
        "Unit 1's own scores helped to place that line.",
        "Like a student helping to set the passing mark.",
        "So we go one level deeper: a loop inside a loop.",
        "Set unit 1 aside. It is the one judged.",
        "Then hide one of the other 19, and train on 18.",
        "Do all 19, and the line ignores unit 1.",
        "Now test unit 1. Above the line: false alarm.",
        "Do this for all 20 units, and count the share flagged.",
    ],
    "h1": [
        "First question: do the sensors react to a fault?",
        "Three faults: blocked air, slow fan, loose panel.",
        "We record before, with, and after each fault.",
        "Each sensor group is compared, before against with.",
        "Next question: does adding vibration help?",
        "We run it with and without vibration, then compare.",
    ],
    "h2": [
        "Second question: which model can we trust?",
        "All four learn from healthy units only.",
        "To pass, catch at least 80% of fault trials.",
        "And raise false alarms on 15% of healthy ones at most.",
        "Why both? Think of a 38 degree fever line.",
        "All rise from 36.5 to about 37.3.",
        'The Wilcoxon test passes: the rise is real.',
        'Detection fails: nobody crosses the line.',
        "Then we compress the 20 numbers using PCA.",
        "It passes if it loses less than 0.03 in AUC.",
    ],
    "h3_h4": [
        "Two more questions remain.",
        "Can one comfort index replace four room readings?",
        "It counts only if the AUC clearly goes up.",
        "Do false alarms rise on units never seen before?",
        "A rise of 5 points or less is acceptable.",
        "We also describe how room conditions affect scores.",
    ],
    "term_auc": [
        'What does AUC tell us?',
        'Take one trial with a fault, and one without.',
        'Did the model score the fault one higher?',
        'Now try every possible pair.',
        'AUC is the share of pairs it gets right.',
        'Now draw it. Slide a line from high to low.',
        'Each fault dot it passes: the curve steps up.',
        'Each healthy dot it passes: a step right.',
        'The area under it, the integral, is the AUC.',
        'Each square is one pair. Same 15 of 16.',
        'One means perfect. A half is a coin toss.',
        'It judges the ranking, before any line is drawn.',
    ],
    "term_tpr_fpr": [
        'Think of a smoke alarm.',
        'A real fire that rings it is a catch.',
        'Burnt toast that rings it is a false alarm.',
        'TPR: of all real fires, how many were caught?',
        'FPR: of all harmless cases, how many rang?',
        'For us, fire means fault, and toast means healthy.',
        'We want 80% caught, and 15% false alarms at most.',
    ],
    "term_wilcoxon_holm": [
        'Did the fault really change the readings?',
        'Compare each before with its after, pair by pair.',
        'The usual tool for this is the paired t-test.',
        'But it expects the changes to form a bell shape.',
        'Our scores may lean one way, with wild values.',
        'So we do not assume a bell shape at all.',
        'Wilcoxon is the non-parametric partner. It ranks.',
        'If it were a bell after all, we lose very little.',
        'Rank the changes from smallest to largest.',
        'Add up the ranks that went up, and down.',
        'If nearly all went up, luck is unlikely.',
        'That chance is the p-value. Small is convincing.',
        'But run 15 tests, and one may win by luck.',
        'Holm sets a stricter bar, strongest result first.',
        'At the first one that fails, we stop.',
    ],
    "term_shapiro_wilk": [
        'Are our changes shaped like a bell? We check.',
        'The check is called the Shapiro-Wilk test.',
        'First, sort the changes, smallest to largest.',
        'Then ask where a perfect bell would put each one.',
        'Plot one against the other. A bell gives a line.',
        'W measures the fit. Close to 1 is a good fit.',
        'Leaning data bends the line, and W drops.',
        'p below 0.05: they do not look like a bell.',
        'A higher p is not proof that they are a bell.',
        'With few values, it can easily miss a bend.',
        'In H1 we report it. Wilcoxon is used anyway.',
        'So the test is set in advance, not picked after.',
    ],
    "intro_3d": [
        'This is a split-type aircon, cooling a room.',
        'It seems fine. But problems can start quietly.',
        'Slightly weaker cooling is easy to miss.',
        'So we place sensors on and around the unit.',
        'A model learns what healthy looks like.',
        'If something looks unusual, check the unit.',
    ],
    "term_bootstrap": [
        'How sure are we about one number?',
        'We cannot repeat the whole study many times.',
        'So we redraw from the data we already have.',
        'Like names from a hat, putting each one back.',
        'Some come out twice. Some not at all.',
        'Work out the number again, 2,000 times.',
        'The spread of answers is the uncertainty range.',
        'A narrow range means a steadier result.',
        'Careful: 95% is not the odds for this one range.',
        'The true value is fixed. This range has it or not.',
        'Imagine repeating the whole study: new ranges.',
        'About 95 in 100 of them would hold the true value.',
    ],
    "term_pca": [
        'Twenty numbers are a lot to look at.',
        'Many of them rise and fall together.',
        'PCA finds the direction with the most spread.',
        'Then the next one, at a right angle.',
        'Like choosing the best angle for a shadow.',
        'Each PC is a weighted mix of the numbers.',
        'The weights are loadings. Most spread wins.',
        'Square a loading to get its percentage.',
        'Within one PC, the percentages add to 100.',
        'A big share does not prove it spots faults.',
        'We keep enough to cover 95% of the spread.',
        'Fewer numbers, nearly the same picture.',
        'Think of compressing a photo, a grid of numbers.',
        'It splits into layers, most important first.',
        'Add the layers back, and the picture sharpens.',
        'A few layers already look like the original.',
        'Tiny details go last. So might a small fault.',
    ],
    "term_pmv": [
        'How warm does a room feel to people?',
        'PMV predicts the average vote of a group.',
        'Minus three is cold. Plus three is hot.',
        'Zero means neutral.',
        'It uses air temperature, humidity and air speed.',
        'Also how active you are, and what you wear.',
        'We fix those: seated work, light clothes.',
        'So one number stands for how the room feels.',
    ],
    "term_z_score": [
        'Is 180 centimetres tall?',
        'It depends on who is around you.',
        'First, find the class average.',
        'Then see how much people usually differ.',
        'A z-score counts those steps from the average.',
        'Zero is typical. Three is very unusual.',
        'We measure each reading against healthy units.',
    ],
    "term_esp_now": [
        'How do the sensor boards send readings?',
        'Wi-Fi usually goes through a router.',
        'ESP-NOW lets boards talk to each other directly.',
        'Like passing a note straight to a friend.',
        'Three of our boards send to one receiver.',
        'The receiver hands the data to the laptop by USB.',
        'Each packet is numbered, so gaps show up.',
        'The current board uses Wi-Fi instead.',
    ],
}


def stamp(seconds):
    return f"00:{seconds // 60:02d}:{seconds % 60:02d},000"


def output_dir(clip):
    """output/<topic>/; a model's data and analogy clips share one folder."""
    if clip.startswith("term_"):
        folder = HERE / "output" / "terms" / clip.removeprefix("term_")
    else:
        folder = HERE / "output" / clip.removesuffix("_data").removesuffix("_analogy")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def write_srt(clip):
    blocks = [f"{i + 1}\n{stamp(i * SLOT)} --> {stamp((i + 1) * SLOT)}\n{text}\n"
              for i, text in enumerate(CLIPS[clip])]
    (output_dir(clip) / f"{clip}.srt").write_text("\n".join(blocks), encoding="utf-8")


def audio_path(clip, number, voice=VOICE):
    return HERE / "audio" / voice / clip / f"line{number}.mp3"


async def speak(clip, voice):
    import edge_tts
    for i, text in enumerate(CLIPS[clip], 1):
        path = audio_path(clip, i, voice)
        path.parent.mkdir(parents=True, exist_ok=True)
        await edge_tts.Communicate(text, voice).save(str(path))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--voice", default=VOICE)
    ap.add_argument("--srt-only", action="store_true")
    args = ap.parse_args()
    for clip in CLIPS:
        write_srt(clip)
        if not args.srt_only:
            asyncio.run(speak(clip, args.voice))


if __name__ == "__main__":
    main()
