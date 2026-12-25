# Transcript brief: one clean Japanese line from two machine readings

The game's story is voice only. Two speech recognisers wrote down every clip; you turn their readings into the Japanese script
the translation and the subtitles are made from. You cannot hear the audio, so reason from both readings, the speaker, the
scene and the names below. No translation here.

Input `work/voice/parts/NAME.tsv`, tab-separated: `id` (clip_line; a new clip number is a new stretch of the scene, clips are
in story order), `start` and `end` (seconds), `who` (guessed speaker), `how` (`mouth` = seen in the game's animation,
reliable; `voice` = voice print, 99% right; `voice?` or empty = weak guess), `a` (Whisper: correct kanji more often, smooths over
fillers), `b` (anime-whisper: hears fillers, tone and casual forms better, misspells names, sometimes adds breaths).

Output `work/voice/parts/NAME.out.tsv`, UTF-8, header `id	who	ja`, exactly one row per input id, same order. Write it with the
Write tool, in one piece, never with a script. Then run `python -X utf8 tools/transcript.py check NAME` and fix what it lists.

## Rules

1. Write what was said: keep casual forms (`あたし`, `してんの`), fillers and stutters that carry character. Where the readings
   differ, take the one that makes sense in the scene; combine them if each got half. Homophone errors are common
   (`刺客の方が` for `遅刻の方が`): read the line aloud in your head and pick the word that fits.
2. Never invent. If neither reading makes sense, write the more likely sounds and add `(?)` at the end of the line.
3. A row can start or end one word off, because the cut follows the timing. Move words to the neighbouring row of the same
   clip when the sentence or the speaker clearly shows it. Never drop or add rows. Do not repeat words the neighbour row has.
4. A row that is only breath, noise, music, or a recogniser's hallucination (`ご視聴ありがとうございました`, a stray `ちゅっ`)
   gets `ja` = `-`. Shouts, laughs and gasps that are voiced (`きゃあ！`, `ふふふ`) are kept.
5. `who`: keep a `mouth` or `voice` guess unless the words prove it wrong; decide weak and empty ones from the dialogue.
   Allowed: Sakie, Natsuki, Moeko, Reiko, Kurumi, Commander, Dandy, Gumeen, Erika, Grams, King, Sharon, Alien, Yahagi, Mimi,
   Witness, Narrator, Man, Woman, Child, Crowd, Song, and `-` if you cannot tell.
6. Two speakers in one row, with no row to move the second one's words to: put `／` between them
   (`エリカちゃん。／なぁに？`); `who` is the first speaker. Short previews (clips x500) are read by one voice.
7. Punctuation: `、。！？…` full width, `「」` for quotes. Numbers as in the reading. No spaces inside a line, no notes other than `(?)`.

## Names (always these spellings)

- 新条咲慧 (Sakie, Metamor Red, the new girl; transforms into メタモルレッド), 佐山捺紀 (Natsuki, メタモルブルー, says ボク),
  友恵もえ子 (Moeko, メタモルイエロー, shy, loves カレーパン), 南百合麗子 (Reiko, メタモルブラック, says ～ですわ),
  高杜くるみ (Kurumi, メタモルパープル, child actress, star of チベットの少女), 大紋寺激 / 大紋寺長官 (Commander), who transforms
  into シャトナー (宇宙刑事シャトナー, battle cry `激者！`).
- ダンディ男爵 (Dandy, メカ貴族), グミーン (Gumeen, wife メグミーン, village ドミーン村), エリカ・ボンバイエ (Erika as a schoolgirl) =
  エリカ姫 / エリカ・フォン・レーベンバウアー, グラムス王子 (Grams), アドニス皇帝 (King), アドニス帝国, シャロン (Sharon, space
  detective), ガンマ星人 (Alien), 矢作順二 (Yahagi, UFO director), 魔法少女ミミ, 魔導王ズータフリード, 魔導士ゾルバ.
- Places: かもめ第三小学校, 伊上町, 南武遊園地, 芝居町. Things: メタモルV, メタモルチェンジ, メタモルアタック, カラード, ヴェルダ獣,
  銀河警察連邦, 太陽系方面警察長官, 代理刑事, 大紋寺体操, 忠誠の帽子, 革命どんぶり, アドニス焼き.
- Met in the script: 汐木まなみ (the former Red, often just まなみ), カラードジェネシス (the five-person finisher), カラード特性,
  マジカル星人 (enemy of the last war), ブブンガ共和国 (where Erika claims to come from), クローンレッド / クローンイエロー, サテライトサーチャー,
  ゲバルト (mineral), プロキシマベータ星系, TV drama 「ドミノ倒し」. Gumeen ends sentences with ～グミン / ～グミ. The voice print
  says `Gumeen` far too often for one-word lines (`うん`, `え？`): believe it only when he is in the scene. The Emperor says 余.
- Attacks: 白鳥の湖, 唐竹割り, 剣の舞い, ウォータースラッシュ, エンジェルウイング, ソードブーメラン, ファイナルソード, Vの字斬り;
  サーベルショット, ブルーソニック, ヒートサイレン, ブリザードショット, スクリュークラッシュ; クオータームーン, ハイヒールキック, ハーフムーン,
  カレーパンノック; デビルズウインドー, デビルズアイ, デビルズワールド, デビルズホーン; 特性注射, メディカルナイフ, 細胞破壊薬,
  超強力しびれ薬, デンタルドリル; シャトナークラッシュ, レーザーXビーム, ボルトフラッシュ, ボルトメディカル; アイアロー, マウスアロー,
  ランドクエイク, リング光線, スペシャルサイクロン. Weapons: エンジェルソード, サーベルガン, 巨大ハリセン, デビルハープーン,
  巨大注射器, プリンセスプラネット.

Report in under 10 lines: rows marked `(?)` (count and the worst three), new recurring names you met with your spelling, and any
clip whose speakers look wrong.
