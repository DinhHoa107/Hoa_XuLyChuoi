# core.py
import re
import pickle
import os
import math
from collections import defaultdict
from underthesea import word_tokenize

DB_FILE = "search_index.pkl"
STOPWORDS = {"là", "của", "và", "những", "các", "thì", "mà", "ở", "với", "cho", "để"}


class Engine:
    def __init__(self):
        self.documents = {}
        self.index = defaultdict(list)
        self.doc_lengths = defaultdict(int)
        self.tf = defaultdict(lambda: defaultdict(int))
        self.load_data()

    def _process_text(self, text):
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        tokens = word_tokenize(text)
        return [t for t in tokens if t not in STOPWORDS and t.strip()]

    def add_document(self, content):
        """Thêm tài liệu và trả về ID"""
        doc_id = len(self.documents) + 1
        self.documents[doc_id] = content
        tokens = self._process_text(content)
        self.doc_lengths[doc_id] = len(tokens)

        # Tính TF
        term_counts = defaultdict(int)
        for token in tokens:
            term_counts[token] += 1

        for token, count in term_counts.items():
            self.tf[token][doc_id] = count
            if doc_id not in self.index[token]:
                self.index[token].append(doc_id)

        self.save_data()
        return doc_id

    def search(self, query, top_k=10):
        query_tokens = self._process_text(query)
        if not query_tokens: return []

        scores = defaultdict(float)
        relevant_docs = set()

        # Lấy danh sách doc chứa từ khóa
        for token in query_tokens:
            if token in self.index:
                relevant_docs.update(self.index[token])

        # Tính điểm TF-IDF
        N = len(self.documents)
        for doc_id in relevant_docs:
            score = 0
            for token in query_tokens:
                if token in self.index and doc_id in self.index[token]:
                    tf = self.tf[token][doc_id] / self.doc_lengths[doc_id]
                    df = len(self.index[token])
                    idf = math.log10(N / df)
                    score += tf * idf
            scores[doc_id] = score

        # Sort kết quả
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

        # Format kết quả trả về (Kèm snippet)
        results = []
        for doc_id, score in ranked:
            original_text = self.documents[doc_id]
            results.append({
                "id": doc_id,
                "score": round(score, 4),
                "snippet": self._create_snippet(original_text, query_tokens),
                "full_text": original_text
            })
        return results

    def _create_snippet(self, text, query_tokens):
        """Tạo đoạn trích dẫn và tô đậm từ khóa (Basic Highlight)"""
        # Đây là logic đơn giản để highlight từ khóa
        # Trong thực tế có thể dùng Regex phức tạp hơn
        highlighted = text
        for token in query_tokens:
            # Tô đậm từ khóa (Case insensitive replace)
            pattern = re.compile(re.escape(token), re.IGNORECASE)
            highlighted = pattern.sub(lambda m: f"<b class='highlight'>{m.group(0)}</b>", highlighted)

        # Cắt ngắn nếu văn bản quá dài (Lấy 200 ký tự đầu)
        if len(highlighted) > 200:
            return highlighted[:200] + "..."
        return highlighted

    def save_data(self):
        with open(DB_FILE, 'wb') as f:
            pickle.dump({'docs': self.documents, 'idx': self.index, 'tf': dict(self.tf), 'dl': dict(self.doc_lengths)},
                        f)

    def load_data(self):
        if os.path.exists(DB_FILE):
            with open(DB_FILE, 'rb') as f:
                data = pickle.load(f)
                self.documents = data['docs']
                self.index = data['idx']
                self.tf = defaultdict(lambda: defaultdict(int), data['tf'])
                self.doc_lengths = defaultdict(int, data['dl'])