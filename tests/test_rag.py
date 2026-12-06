import unittest

from backend.rag import Chunk, extractive_answer, retrieve, split_text


class RagTests(unittest.TestCase):
    def test_split_text_preserves_all_words_across_overlapping_chunks(self):
        words = [f"word{index}" for index in range(25)]
        chunks = split_text(" ".join(words), chunk_size=10, overlap=2)

        self.assertEqual(len(chunks), 4)
        self.assertTrue(chunks[0].endswith("word9"))
        self.assertTrue(chunks[1].startswith("word8"))
        self.assertIn("word24", chunks[-1])

    def test_retrieve_ranks_chunks_relevant_to_query(self):
        chunks = [
            Chunk("1", "intro.pdf", 1, "Cats are playful animals that like naps."),
            Chunk("2", "rag.pdf", 3, "Retrieval augmented generation uses retrieved context for language models."),
        ]

        self.assertEqual(retrieve("retrieval augmented generation", chunks)[0].filename, "rag.pdf")

    def test_empty_retrieval_returns_setup_guidance(self):
        answer = extractive_answer("unrelated question", [])

        self.assertIn("couldn't find matching content", answer)


if __name__ == "__main__":
    unittest.main()
