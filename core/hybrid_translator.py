import json
import time
import sqlite3
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Tuple
from langgraph.graph import StateGraph, END
from crewai import Agent, Task, Crew
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import WikipediaAPIWrapper
from dotenv import load_dotenv
import os
import logging
import evaluate
import numpy as np
from transformers import pipeline
from collections import defaultdict

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedTranslationMemory:
    def __init__(self, db_path="enhanced_memory.db"):
        self.conn = sqlite3.connect(db_path)
        self._init_db()
    
    def _init_db(self):
        c = self.conn.cursor()
        # Main translation memory
        c.execute('''CREATE TABLE IF NOT EXISTS translations
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      source_text TEXT NOT NULL,
                      source_lang TEXT NOT NULL,
                      target_lang TEXT NOT NULL,
                      translation TEXT NOT NULL,
                      metadata TEXT,
                      domain TEXT,
                      sentiment_score REAL,
                      word_choices TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Word choice database
        c.execute('''CREATE TABLE IF NOT EXISTS word_choices
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      word TEXT NOT NULL,
                      language TEXT NOT NULL,
                      synonyms TEXT,
                      sentiment_score REAL,
                      usage_examples TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Language issue patterns
        c.execute('''CREATE TABLE IF NOT EXISTS language_issues
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      issue_type TEXT NOT NULL,
                      pattern TEXT NOT NULL,
                      solution TEXT,
                      language TEXT NOT NULL,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        self.conn.commit()

    def get_word_choices(self, word: str, lang: str) -> List[Dict]:
        c = self.conn.cursor()
        c.execute('''SELECT synonyms, sentiment_score FROM word_choices 
                     WHERE word=? AND language=?''', (word, lang))
        result = c.fetchone()
        if result:
            return {
                "synonyms": json.loads(result[0]),
                "sentiment_score": result[1]
            }
        return None

    def add_word_choice(self, word: str, lang: str, synonyms: List[str], sentiment: float):
        c = self.conn.cursor()
        c.execute('''INSERT INTO word_choices 
                    (word, language, synonyms, sentiment_score)
                    VALUES (?, ?, ?, ?)''',
                 (word, lang, json.dumps(synonyms), sentiment))
        self.conn.commit()

    def get_translation(self, text: str, source_lang: str, target_lang: str) -> Optional[str]:
        c = self.conn.cursor()
        c.execute('''SELECT translation, sentiment_score FROM translations 
                     WHERE source_text=? AND source_lang=? AND target_lang=?''',
                 (text, source_lang, target_lang))
        return c.fetchone()

    def add_translation(self, text: str, source_lang: str, target_lang: str, 
                       translation: str, metadata: Dict, sentiment: float):
        c = self.conn.cursor()
        c.execute('''INSERT INTO translations 
                    (source_text, source_lang, target_lang, translation, 
                     metadata, sentiment_score)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                 (text, source_lang, target_lang, translation, 
                  json.dumps(metadata), sentiment))
        self.conn.commit()

    def get_language_issue(self, issue_type: str, lang: str) -> Optional[Dict]:
        c = self.conn.cursor()
        c.execute('''SELECT pattern, solution FROM language_issues 
                     WHERE issue_type=? AND language=?''', (issue_type, lang))
        result = c.fetchone()
        if result:
            return {"pattern": result[0], "solution": result[1]}
        return None

class SentimentAnalyzer:
    def __init__(self):
        self.analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
        self.multilingual_analyzer = pipeline("text-classification", model="nlptown/bert-base-multilingual-uncased-sentiment")
    
    def analyze(self, text: str, lang: str = "en") -> Dict:
        try:
            if lang == "en":
                result = self.analyzer(text)
            else:
                result = self.multilingual_analyzer(text)
            
            return {
                "sentiment": result[0]['label'],
                "score": result[0]['score']
            }
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {str(e)}")
            return {"sentiment": "neutral", "score": 0.5}

class MonolingualProcessor:
    def __init__(self):
        self.memory = EnhancedTranslationMemory()
        self.sentiment = SentimentAnalyzer()
        self.coherence_model = pipeline("text-generation", model="gpt2")
    
    def analyze_text(self, text: str, lang: str) -> Dict:
        analysis = {
            "sentiment": self.sentiment.analyze(text, lang),
            "word_choices": {},
            "coherence_issues": [],
            "language_specific_issues": []
        }
        
        # Analyze word by word
        words = text.split()
        for word in words:
            if len(word) > 3:  # Skip short words
                word_info = self.memory.get_word_choices(word, lang)
                if word_info:
                    analysis["word_choices"][word] = word_info
        
        # Check coherence
        coherence = self._check_coherence(text, lang)
        if coherence.get("issues"):
            analysis["coherence_issues"] = coherence["issues"]
        
        # Check language-specific issues
        common_issues = ["preposition_usage", "conjunction_placement", "article_usage"]
        for issue in common_issues:
            lang_issue = self.memory.get_language_issue(issue, lang)
            if lang_issue:
                analysis["language_specific_issues"].append(lang_issue)
        
        return analysis
    
    def _check_coherence(self, text: str, lang: str) -> Dict:
        prompt = f"Analyze this {lang} text for coherence issues:\n{text}\n\nReturn JSON with 'issues' list"
        try:
            result = self.coherence_model(prompt, max_length=200)
            return json.loads(result[0]['generated_text'])
        except:
            return {"issues": []}

class BrainInspiredTranslator:
    def __init__(self):
        self.memory = EnhancedTranslationMemory()
        self.sentiment = SentimentAnalyzer()
        self.monolingual = MonolingualProcessor()
        self.wikipedia = WikipediaAPIWrapper()
        self.llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)
        self.agents = self._initialize_agents()
    
    def _initialize_agents(self) -> Dict:
        return {
            "sentiment": {
                "analyze": lambda text, lang: self.sentiment.analyze(text, lang)
            },
            "word_choice": {
                "select": self._select_best_word
            },
            "coherence": {
                "check": self._check_coherence,
                "improve": self._improve_coherence
            },
            "issue_resolver": {
                "resolve": self._resolve_language_issues
            }
        }
    
    def translate(self, text: str, source_lang: str, target_lang: str, metadata: Dict) -> Dict:
        start_time = time.time()
        process_log = []
        process_log = []
        
        # Step 1: Monolingual analysis
        process_log.append("🔍 Starting monolingual analysis")
        mono_analysis = self.monolingual.analyze_text(text, source_lang)
        process_log.append(f"Monolingual analysis complete: {json.dumps(mono_analysis, indent=2)}")
        
        # Step 2: Check translation memory
        process_log.append("📚 Checking translation memory")
        tm_result = self.memory.get_translation(text, source_lang, target_lang)
        if tm_result:
            process_log.append("Translation found in memory")
            return {
                "translation": tm_result[0],
                "process_log": process_log,
                "sentiment_score": tm_result[1],
                "from_memory": True
            }
        
        # Step 3: Sentiment-aware translation
        process_log.append("🧠 Performing sentiment-aware translation")
        translation = self._translate_with_sentiment(text, source_lang, target_lang, mono_analysis)
        process_log.append(f"Initial translation: {translation}")
        
        # Step 4: Word choice optimization
        process_log.append("🔎 Optimizing word choices")
        optimized = self._optimize_word_choices(translation, target_lang, mono_analysis)
        process_log.append(f"After word choice optimization: {optimized}")
        
        # Step 5: Coherence improvement
        process_log.append("🔄 Improving coherence")
        coherent = self._improve_coherence(optimized, target_lang)
        process_log.append(f"After coherence improvement: {coherent}")
        
        # Step 6: Final sentiment alignment
        process_log.append("🎚️ Aligning final sentiment")
        final_translation = self._align_sentiment(coherent, text, source_lang, target_lang)
        sentiment_score = self.sentiment.analyze(final_translation, target_lang)['score']
        process_log.append(f"Final translation: {final_translation}")
        
        # Store in memory
        self.memory.add_translation(text, source_lang, target_lang, 
                                  final_translation, metadata, sentiment_score)
        
        return {
            "translation": final_translation,
            "process_log": process_log,
            "sentiment_score": sentiment_score,
            "processing_time": time.time() - start_time
        }
    
    def _translate_with_sentiment(self, text: str, source_lang: str, 
                                target_lang: str, analysis: Dict) -> str:
        sentiment = analysis['sentiment']
        prompt = f"""Translate this text from {source_lang} to {target_lang} while preserving the {sentiment['sentiment']} sentiment (confidence: {sentiment['score']:.2f}):
        
        Text: {text}
        
        Guidelines:
        - Maintain original meaning
        - Preserve sentiment tone
        - Use natural {target_lang} expressions
        
        Return ONLY the translated text."""
        
        response = self.llm.invoke(prompt)
        return response.content.strip()
    
    def _select_best_word(self, word: str, lang: str, context: Dict) -> str:
        # Check memory first
        word_info = self.memory.get_word_choices(word, lang)
        if not word_info:
            # Get from Wikipedia if not in memory
            wiki_results = self.wikipedia.run(f"synonyms for {word} in {lang}")
            if wiki_results:
                synonyms = self._extract_synonyms(wiki_results)
                sentiment = self.sentiment.analyze(word, lang)['score']
                self.memory.add_word_choice(word, lang, synonyms, sentiment)
                word_info = {"synonyms": synonyms, "sentiment_score": sentiment}
        
        if word_info and word_info['synonyms']:
            # Select synonym with closest sentiment to original
            target_sentiment = context.get('sentiment_score', 0.5)
            best_match = min(word_info['synonyms'], 
                           key=lambda x: abs(self.sentiment.analyze(x, lang)['score'] - target_sentiment))
            return best_match
        return word
    
    def _optimize_word_choices(self, text: str, lang: str, analysis: Dict) -> str:
        words = text.split()
        optimized = []
        for word in words:
            if word.lower() in analysis['word_choices']:
                optimized.append(self._select_best_word(
                    word, lang, 
                    analysis['word_choices'][word.lower()]
                ))
            else:
                optimized.append(word)
        return ' '.join(optimized)
    
    def _improve_coherence(self, text: str, lang: str) -> str:
        prompt = f"""Improve the coherence of this {lang} text:
        
        {text}
        
        Focus on:
        - Logical flow between sentences
        - Proper use of conjunctions
        - Consistent terminology
        
        Return ONLY the improved text."""
        
        response = self.llm.invoke(prompt)
        return response.content.strip()
    
    def _align_sentiment(self, text: str, source_text: str, 
                        source_lang: str, target_lang: str) -> str:
        source_sentiment = self.sentiment.analyze(source_text, source_lang)
        target_sentiment = self.sentiment.analyze(text, target_lang)
        
        if abs(source_sentiment['score'] - target_sentiment['score']) > 0.2:
            prompt = f"""Adjust this {target_lang} text to better match the source sentiment:
            
            Source ({source_lang}) sentiment: {source_sentiment['sentiment']} ({source_sentiment['score']:.2f})
            Current ({target_lang}) sentiment: {target_sentiment['sentiment']} ({target_sentiment['score']:.2f})
            
            Text to adjust:
            {text}
            
            Return ONLY the adjusted text."""
            
            response = self.llm.invoke(prompt)
            return response.content.strip()
        return text
    
    def _extract_synonyms(self, wiki_text: str) -> List[str]:
        try:
            # Simple extraction - could be enhanced
            synonyms = []
            for line in wiki_text.split('\n'):
                if 'synonym' in line.lower():
                    parts = line.split(':')
                    if len(parts) > 1:
                        synonyms.extend(parts[1].split(','))
            return [s.strip() for s in synonyms if s.strip()]
        except:
            return []