
import wikipedia
from flask import Flask, request, jsonify, render_template
from core import Engine

app = Flask(__name__)
search_engine = Engine()

# Cấu hình Wikipedia sang tiếng Việt
wikipedia.set_lang("vi")


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/api/search', methods=['GET'])
def search_api():
    query = request.args.get('q', '')
    if not query: return jsonify([])
    results = search_engine.search(query)
    return jsonify(results)


# --- TÍNH NĂNG MỚI: TỰ ĐỘNG CRAWL DỮ LIỆU ---
@app.route('/api/learn', methods=['POST'])
def learn_topic():
    data = request.json
    topic = data.get('topic')

    if not topic:
        return jsonify({"error": "Thiếu chủ đề"}), 400

    try:
        # 1. Tìm kiếm chủ đề trên Wiki
        print(f"Dang tim hieu ve: {topic}...")
        search_results = wikipedia.search(topic)

        if not search_results:
            return jsonify({"error": "Không tìm thấy chủ đề này trên Wiki"}), 404

        # 2. Lấy nội dung bài viết đầu tiên tìm được
        # auto_suggest=False để tránh nó tự sửa sai lung tung
        page_content = wikipedia.summary(search_results[0], auto_suggest=False)

        # 3. Nạp vào Search Engine
        doc_id = search_engine.add_document(page_content)

        return jsonify({
            "status": "success",
            "message": f"Đã học xong về '{search_results[0]}'",
            "preview": page_content[:100] + "...",
            "doc_id": doc_id
        })

    except wikipedia.exceptions.DisambiguationError as e:
        return jsonify({"error": f"Từ khóa quá chung chung, ý bạn là: {e.options[:3]}"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)