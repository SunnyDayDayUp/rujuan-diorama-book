package com.rujuan.reader.content

/** Letters use the original shot IDs, so inserting another page does not change their actions. */
internal enum class LetterFace(val hint: String) {
    WISH("把信放进红袜"),
    ADDRESS("轻点卡背放回去"),
    ENVELOPE("轻点信封拆信"),
    INVITATION("按下红印，去极地"),
    WISH_OPEN("看完了，放回去"),
    POSTCARD("轻点贺卡翻面"),
    REPLY("点「最喜欢的东西」");

    companion object {
        // Opening the second or third shot directly must not reveal a miniature set.
        fun onEntry(id: String) = when (id) {
            "seal-14", "seal-46" -> INVITATION
            "reply-6", "reply-25" -> REPLY
            else -> null
        }
        fun onPick(gate: WaitFor) = when (gate) {
            WaitFor.SOCK -> WISH
            WaitFor.LETTER -> ENVELOPE
            WaitFor.TURN -> POSTCARD
            else -> null
        }
        fun canContinue(current: String, next: String) =
            onEntry(next) != null && current.substringBefore('-') == next.substringBefore('-')
    }
}

/** Partition edited lines using the recording's original cue boundaries. */
internal data class LetterCopy(
    val invitation: String,
    val finePrint: String,
    val wish: String,
    val intro: String,
    val word: String,
    val ending: String
) {
    companion object {
        fun read(lines: Map<String, List<Cue>>): LetterCopy {
            fun passage(group: String, from: Int, end: Int) = lines.getValue(group)
                .filter { it.extraId == null && it.sourceStart in from until end }.joinToString("") { it.text }
            // The printed thank-you ends at the Christmas greeting. Later
            // dialogue belongs to the spoken scene, never to the card.
            val card = passage("reply", 7730, 20370)
            // Keep a working touch target when an editor replaces the original wording.
            val word = when {
                "最喜欢的东西" in card -> "最喜欢的东西"
                "东西" in card -> "东西"
                else -> card.takeLast(6).ifBlank { "展开贺卡" }
            }
            return LetterCopy(
                passage("seal", 16380, 29340), passage("seal", 29340, 42470),
                passage("cloud", 23800, 36000) + passage("window", 1000, 29570),
                card.substringBefore(word), word, card.substringAfter(word)
            )
        }
    }
}
