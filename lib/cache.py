import os
import re
import json
import shutil
import sqlite3
import sys
import os.path
import tempfile
from datetime import datetime
from glob import glob

from calibre.utils.localization import _  # type: ignore

from .utils import size_by_unit
from .config import get_config


load_translations()  # type: ignore


class Paragraph:
    def __init__(
            self, id, md5, raw, original, ignored=False, attributes=None,
            page=None, translation=None, engine_name=None, target_lang=None):
        self.id = id
        self.md5 = md5
        self.raw = raw
        self.original = original
        self.ignored = ignored
        self.attributes = attributes
        self.page = page
        self.translation = translation
        self.engine_name = engine_name
        self.target_lang = target_lang

        self.row = -1
        self.is_cache = False
        self.error = None
        self.aligned = True

    def get_attributes(self) -> dict:
        if self.attributes:
            return json.loads(self.attributes)
        return {}

    def is_alignment(self, separator: str) -> bool:
        if self.translation is None or self.translation.strip() == '':
            return True
        pattern = re.compile(separator)
        count_original = len(pattern.split(self.original.strip()))
        count_translation = len(pattern.split(self.translation.strip()))
        return count_original == count_translation

    def do_aligment(self, separator: str) -> None:
        """Verify alignment status if the translation is misaligned."""
        # Check if translation is aligned with original
        if self.translation is None or self.is_alignment(separator):
            return

        # Get counts
        pattern = re.compile(separator)
        original_parts = pattern.split(self.original.strip())
        translation_parts = pattern.split(self.translation.strip())
        count_original = len(original_parts)
        count_translation = len(translation_parts)

        # Strategy 1: Try adding empty lines between paragraphs
        if count_translation < count_original:
            single_separator = separator[0]
            lines = self.translation.split(single_separator)
            processed_lines = []
            # Add empty line after non-empty line if next line is also non-empty.
            for i, line in enumerate(lines):
                processed_lines.append(line)
                if (line.strip() and i + 1 < len(lines) and lines[i + 1].strip()):
                    processed_lines.append('')
            self.translation = single_separator.join(processed_lines)

            # Check if strategy 1 worked
            if self.is_alignment(separator):
                return

        # Strategy 2: Try intelligent split based on sentence patterns
        if count_translation < count_original:
            self.translation = self._smart_split_translation(
                self.translation, separator, count_original, count_translation)

            # Check if strategy 2 worked
            if self.is_alignment(separator):
                return

        # Strategy 3: Try merging translation parts based on length similarity
        if count_translation > count_original:
            self.translation = self._smart_merge_translation(
                translation_parts, separator, count_original)

            # Check if strategy 3 worked
            if self.is_alignment(separator):
                return

    def _smart_split_translation(self, translation: str, separator: str,
                                  target_count: int, current_count: int) -> str:
        """Intelligently split translation to match target count."""
        parts_needed = target_count - current_count
        if parts_needed <= 0:
            return translation

        # Strategy A0: Try to split at common structural patterns
        # Patterns for tables, scenarios, sections, bullets, etc.
        structural_patterns = [
            # Section headers: Gerund-style titles (English)
            # "Axiomatizing This Representation", "Understanding The Model"
            r'(\s+)(Axiomatizing\s+[A-Z][a-z]+)',   # Axiomatizing This...
            r'(\s+)(Understanding\s+[A-Z][a-z]+)',  # Understanding The...
            r'(\s+)(Representing\s+[A-Z][a-z]+)',   # Representing This...
            r'(\s+)(Analyzing\s+[A-Z][a-z]+)',      # Analyzing The...
            r'(\s+)(Modeling\s+[A-Z][a-z]+)',       # Modeling The...
            r'(\s+)(Defining\s+[A-Z][a-z]+)',       # Defining The...
            r'(\s+)(Extending\s+[A-Z][a-z]+)',      # Extending The...
            r'(\s+)(Introducing\s+[A-Z][a-z]+)',    # Introducing The...
            r'(\s+)(Comparing\s+[A-Z][a-z]+)',      # Comparing The...
            r'(\s+)(Applying\s+[A-Z][a-z]+)',       # Applying The...
            # Section headers: Gerund-style titles (Spanish)
            # "Axiomatizando esta representación", "Entendiendo el modelo"
            r'(\s+)(Axiomatizando\s+[a-z]+)',       # Axiomatizando esta...
            r'(\s+)(Entendiendo\s+[a-z]+)',         # Entendiendo el...
            r'(\s+)(Representando\s+[a-z]+)',       # Representando esta...
            r'(\s+)(Analizando\s+[a-z]+)',          # Analizando el...
            r'(\s+)(Modelando\s+[a-z]+)',           # Modelando el...
            r'(\s+)(Definiendo\s+[a-z]+)',          # Definiendo el...
            r'(\s+)(Extendiendo\s+[a-z]+)',         # Extendiendo el...
            r'(\s+)(Introduciendo\s+[a-z]+)',       # Introduciendo el...
            r'(\s+)(Comparando\s+[a-z]+)',          # Comparando el...
            r'(\s+)(Aplicando\s+[a-z]+)',           # Aplicando el...
            # Generic gerund pattern: any -ing/-ando/-endo word followed by This/The/A
            r'(\s+)([A-Z][a-z]+ing\s+(?:This|The|A|An)\s+[A-Z])',  # English gerund titles
            r'(\s+)([A-Z][a-z]+ando\s+(?:esta|este|el|la|los|las)\s)',  # Spanish -ando
            r'(\s+)([A-Z][a-z]+endo\s+(?:esta|este|el|la|los|las)\s)',  # Spanish -endo
            r'(\s+)([A-Z][a-z]+iendo\s+(?:esta|este|el|la|los|las)\s)', # Spanish -iendo
            # TOC/Title splitting: question followed by new title
            r'(\?\s+)(\u00bf[A-Z])',                # ? ¿Q - Spanish question after question
            r'(\?\s+)([A-Z][a-záéíóúñ]+\s+[a-záéíóúñ]+)',  # ? Word word - new title after ?
            r'(\.\s+)(\u00bf[A-Z])',                # . ¿Q - Spanish question after period
            # Bullet points and list items
            r'(\s+)(\u2022\s)',                     # Bullet: •
            r'(\s+)(\u2013\s)',                     # En-dash: –
            r'(\s+)(\u2014\s)',                     # Em-dash: —
            r'(\s+)(\*\s+[A-Z])',                   # Asterisk bullet: * Text
            r'(\s+)(-\s+[A-Z])',                    # Hyphen bullet: - Text
            # Tables, figures, chapters
            r'(\s+)(Table\s+\d+[\.\d]*)',           # Table 8.3, Table 1.2.3
            r'(\s+)(Scenario\s+[A-Z])',             # Scenario A, Scenario F
            r'(\s+)(Figure\s+\d+[\.\d]*)',          # Figure 1, Figure 2.1
            r'(\s+)(Chapter\s+\d+)',                # Chapter 1, Chapter 2
            r'(\s+)(Section\s+\d+[\.\d]*)',         # Section 1, Section 1.2
            r'(\s+)(Tabla\s+\d+[\.\d]*)',           # Spanish: Tabla 8.3
            r'(\s+)(Escenario\s+[A-Z])',            # Spanish: Escenario A
            r'(\s+)(Figura\s+\d+[\.\d]*)',          # Spanish: Figura 1
            r'(\s+)(Cap[ií]tulo\s+\d+)',            # Spanish: Capitulo 1
            r'(\s+)(Secci[oó]n\s+\d+[\.\d]*)',      # Spanish: Seccion 1
        ]

        for struct_pattern in structural_patterns:
            matches = list(re.finditer(struct_pattern, translation, re.IGNORECASE))
            if len(matches) >= parts_needed:
                result = self._split_at_matches(
                    translation, matches, parts_needed, target_count, separator)
                if result:
                    return result

        # Strategy A: Try to split at numbered reference patterns
        # Patterns like "3. Mark R." or "1. Compare" that indicate new sections
        numbered_pattern = r'(\s+)(\d+\.\s+[A-Z])'
        matches = list(re.finditer(numbered_pattern, translation))

        if len(matches) >= parts_needed:
            result = self._split_at_matches(
                translation, matches, parts_needed, target_count, separator)
            if result:
                return result

        # Strategy B: Try to split at sentence boundaries
        sentence_endings = [
            r'([.!?\u3002\uff01\uff1f]+["\'"\'"\u00bb]?\s+)',
            r'([.!?\u3002\uff01\uff1f]+)',
            r'(\n)',
        ]

        for pattern in sentence_endings:
            potential_parts = re.split(pattern, translation)
            sentences = []
            current = ''
            for i, part in enumerate(potential_parts):
                current += part
                if re.match(pattern, part) or i == len(potential_parts) - 1:
                    if current.strip():
                        sentences.append(current.strip())
                    current = ''

            if len(sentences) >= target_count:
                parts_per_section = len(sentences) / target_count
                result_parts = []
                current_section = []
                for i, sentence in enumerate(sentences):
                    current_section.append(sentence)
                    if len(current_section) >= parts_per_section or i == len(sentences) - 1:
                        result_parts.append(' '.join(current_section))
                        current_section = []
                        if len(result_parts) == target_count - 1:
                            if i < len(sentences) - 1:
                                result_parts.append(' '.join(sentences[i + 1:]))
                            break

                if len(result_parts) == target_count:
                    return separator.join(result_parts)

        # Strategy C: Use original paragraph lengths as guide
        # Split translation proportionally based on original lengths
        original_parts = re.compile(separator).split(self.original.strip())
        if len(original_parts) == target_count:
            total_orig_len = sum(len(p) for p in original_parts)
            if total_orig_len > 0:
                result_parts = []
                remaining_text = translation
                for i, orig_part in enumerate(original_parts[:-1]):
                    # Calculate proportional length
                    proportion = len(orig_part) / total_orig_len
                    target_len = int(len(translation) * proportion)

                    # Find best split point near target_len
                    best_split = self._find_best_split_point(
                        remaining_text, target_len)
                    if best_split > 0:
                        result_parts.append(remaining_text[:best_split].strip())
                        remaining_text = remaining_text[best_split:].strip()
                    else:
                        break

                # Add remaining text as last part
                if remaining_text:
                    result_parts.append(remaining_text)

                if len(result_parts) == target_count:
                    return separator.join(result_parts)

        return translation

    def _find_best_split_point(self, text: str, target_pos: int) -> int:
        """Find the best position to split text near target_pos."""
        if target_pos >= len(text):
            return 0

        # Search window around target position
        window = min(100, len(text) // 4)
        start = max(0, target_pos - window)
        end = min(len(text), target_pos + window)

        # Priority 1: Split before numbered references (e.g., "3. Mark")
        numbered_match = re.search(r'\s+(\d+\.\s+[A-Z])', text[start:end])
        if numbered_match:
            return start + numbered_match.start() + 1

        # Priority 2: Split after sentence ending punctuation
        best_pos = 0
        best_distance = window + 1

        for match in re.finditer(r'[.!?]\s+', text[start:end]):
            pos = start + match.end()
            distance = abs(pos - target_pos)
            if distance < best_distance:
                best_distance = distance
                best_pos = pos

        if best_pos > 0:
            return best_pos

        # Priority 3: Split at any whitespace
        for match in re.finditer(r'\s+', text[start:end]):
            pos = start + match.start()
            distance = abs(pos - target_pos)
            if distance < best_distance:
                best_distance = distance
                best_pos = pos

        return best_pos

    def _split_at_matches(self, translation: str, matches: list,
                          parts_needed: int, target_count: int,
                          separator: str) -> str | None:
        """Split translation at match positions."""
        result_parts = []
        last_end = 0
        splits_made = 0

        for match in matches:
            if splits_made >= parts_needed:
                break
            # Get position just before the matched text
            split_pos = match.start() + len(match.group(1))
            if split_pos > last_end:
                part = translation[last_end:split_pos].strip()
                if part:
                    result_parts.append(part)
                    splits_made += 1
                last_end = split_pos

        # Add remaining text
        remaining = translation[last_end:].strip()
        if remaining:
            result_parts.append(remaining)

        if len(result_parts) == target_count:
            return separator.join(result_parts)
        return None

    def _smart_merge_translation(self, translation_parts: list, separator: str,
                                  target_count: int) -> str:
        """Intelligently merge translation parts to match target count."""
        if len(translation_parts) <= target_count:
            return separator.join(translation_parts)

        # Merge consecutive small parts
        merged_parts = []
        i = 0
        while i < len(translation_parts) and len(merged_parts) < target_count:
            if len(merged_parts) == target_count - 1:
                # Last part: merge all remaining
                merged_parts.append(' '.join(translation_parts[i:]))
                break
            else:
                # Determine how many parts to merge
                remaining_parts = len(translation_parts) - i
                remaining_slots = target_count - len(merged_parts)
                parts_per_slot = remaining_parts / remaining_slots

                # Merge based on calculated ratio
                merge_count = max(1, int(parts_per_slot))
                merged_parts.append(' '.join(translation_parts[i:i + merge_count]))
                i += merge_count

        return separator.join(merged_parts)


def default_cache_path():
    if sys.platform == 'win32':
        # Use LOCALAPPDATA for Windows to avoid temp directory changes
        local_appdata = os.environ.get('LOCALAPPDATA')
        if local_appdata:
            path = os.path.join(
                local_appdata,
                'calibre-cache',
                'plugins',
                'ebook-translator')
        else:
            # Fallback to user profile if LOCALAPPDATA is not available
            path = os.path.join(
                os.path.expanduser('~'),
                'AppData',
                'Local',
                'calibre-cache',
                'plugins',
                'ebook-translator')
    else:
        # For macOS and Linux, keep using temp directory
        path = os.path.join(
            tempfile.gettempdir(), 'com.bookfere.Calibre.EbookTranslator')

    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)
    return path


def custom_cache_path():
    config = get_config()
    path = config.get('cache_path')
    if path and os.path.exists(path):
        return path
    path = default_cache_path()
    config.save(cache_path=path)
    return path


class TranslationCache:
    fresh = True
    dir_path = custom_cache_path()
    cache_path = os.path.join(dir_path, 'cache')
    temp_path = os.path.join(dir_path, 'temp')

    def __init__(self, identity, persistence=True):
        """:persistence: We use two types of cache, one is used temporarily for
        communication, and another one is used to cache translations, which
        avoids the need for retranslation.
        """
        self.identity = identity
        self.persistence = persistence
        self.file_path = self._path(identity)
        # An interruption may occur, resulting in the cache size being less
        # than 50,000 bytes. Therefore, we need to resave it again.
        if os.path.exists(self.file_path) and self.size() > 50000:
            self.fresh = False
        self.cache_only = False
        self.connection = sqlite3.connect(
            self.file_path, check_same_thread=False)
        self.cursor = self.connection.cursor()
        self.cursor.execute(
            'CREATE TABLE IF NOT EXISTS cache('
            'id UNIQUE, md5 UNIQUE, raw, original, ignored, '
            'attributes DEFAULT NULL, page DEFAULT NULL,'
            'translation DEFAULT NULL, engine_name DEFAULT NULL, '
            'target_lang DEFAULT NULL)')
        self.cursor.execute(
            'CREATE TABLE IF NOT EXISTS info(key UNIQUE, value)')

    @classmethod
    def move(cls, dest):
        for dir_path in glob(os.path.join(cls.dir_path, '*')):
            if os.path.exists(dir_path):
                shutil.move(dir_path, dest)
        cls.dir_path = dest
        cls.cache_path = os.path.join(dest, 'cache')
        cls.temp_path = os.path.join(dest, 'temp')

    @classmethod
    def count(cls):
        total = 0
        for file_path in glob(os.path.join(cls.cache_path, '*.db')):
            total += os.path.getsize(file_path)
        return size_by_unit(total, 'MB')

    @classmethod
    def remove(cls, filename):
        file_path = os.path.join(cls.cache_path, filename)
        if os.path.exists(file_path):
            os.remove(file_path)

    @classmethod
    def clean(cls):
        for filename in os.listdir(cls.cache_path):
            cls.remove(filename)

    @classmethod
    def get_list(cls):
        names = []
        for file_path in glob(os.path.join(cls.cache_path, '*.db')):
            name = os.path.basename(file_path)
            cache = cls(os.path.splitext(name)[0])
            title = cache.get_info('title') or '[%s]' % _('Unknown')
            engine = cache.get_info('engine_name')
            lang = cache.get_info('target_lang')
            merge = int(cache.get_info('merge_length') or 0)
            size = size_by_unit(os.path.getsize(file_path), 'MB')
            time = datetime.fromtimestamp(os.path.getmtime(file_path)) \
                .strftime('%Y-%m-%d %H:%M:%S')
            names.append((title, engine, lang, merge, size, time, name))
            cache.close()
        return names

    def _path(self, name):
        if not os.path.exists(self.dir_path):
            os.mkdir(self.dir_path)
        cache_dir = self.cache_path
        if not self.is_persistence():
            cache_dir = self.temp_path
        if not os.path.exists(cache_dir):
            os.mkdir(cache_dir)
        return os.path.join(cache_dir, '%s.db' % name)

    def size(self):
        return os.path.getsize(self.file_path)

    def is_fresh(self):
        return self.fresh

    def get_identity(self):
        return self.identity

    def is_persistence(self):
        return self.persistence

    def set_cache_only(self, cache_only):
        self.cache_only = cache_only

    def set_info(self, key, value):
        self.cursor.execute(
            'INSERT INTO info VALUES (?1, ?2) '
            'ON CONFLICT (KEY) DO UPDATE SET value=excluded.value',
            (key, value))
        self.connection.commit()

    def get_info(self, key):
        resource = self.cursor.execute(
            'SELECT value FROM info WHERE key=?', (key,))
        result = resource.fetchone()
        return result[0] if result else None

    def del_info(self, key):
        self.cursor.execute(
            'DELETE FROM info WHERE key=?', (key,))
        self.connection.commit()

    def save(self, original_group):
        if self.is_fresh():
            for original_unit in original_group:
                self.add(*original_unit)
            self.connection.commit()

    def all(self):
        resource = self.cursor.execute('SELECT * FROM cache WHERE NOT ignored')
        return resource.fetchall()

    def get(self, ids):
        placeholders = ', '.join(['?'] * len(ids))
        resource = self.cursor.execute(
            'SELECT * FROM cache WHERE id IN (%s) ' % placeholders, tuple(ids))
        return resource.fetchall()

    def first(self, **kwargs):
        if kwargs:
            data = ' AND '.join(['%s=?' % column for column in kwargs])
            resource = self.cursor.execute(
                'SELECT * FROM cache WHERE %s' % data, tuple(kwargs.values()))
        else:
            resource = self.cursor.execute('SELECT * FROM cache LIMIT 1')
        return resource.fetchone()

    def add(self, id, md5, raw, original, ignored=False, attributes=None,
            page=None):
        self.cursor.execute(
            'INSERT INTO cache VALUES ('
            '?1, ?2, ?3, ?4, ?5, ?6, ?7, NULL, NULL, NULL'
            ') ON CONFLICT DO NOTHING',
            (id, md5, raw, original, ignored, attributes, page))
        # self.connection.commit()

    def update(self, ids, **kwargs):
        ids = ids if isinstance(ids, list) else [ids]
        data = ', '.join(['%s=?' % column for column in kwargs.keys()])
        placeholders = ', '.join(['?'] * len(ids))
        self.cursor.execute(
            'UPDATE cache SET %s WHERE id IN (%s)' % (data, placeholders),
            tuple(list(kwargs.values()) + ids))
        self.connection.commit()

    def ignore(self, ids):
        self.update(ids, ignored=True)

    def delete(self, ids):
        placeholders = ', '.join(['?'] * len(ids))
        self.cursor.execute(
            'DELETE FROM cache WHERE id IN (%s)' % placeholders, tuple(ids))
        self.connection.commit()

    def close(self):
        self.cursor.close()
        self.connection.commit()
        self.connection.close()

    def destroy(self):
        self.close()
        if os.path.exists(self.file_path):
            os.remove(self.file_path)

    def done(self):
        if not self.persistence:
            self.destroy()

    def paragraph(self, id=None):
        return Paragraph(*self.first(id=id))

    def get_paragraphs(self, ids):
        return [Paragraph(*item) for item in self.get(ids)]

    def all_paragraphs(self):
        paragraphs = []
        for item in self.all():
            paragraph = Paragraph(*item)
            if self.cache_only and not paragraph.translation:
                continue
            paragraphs.append(paragraph)
        return paragraphs

    def update_paragraph(self, paragraph):
        self.update(
            paragraph.id, translation=paragraph.translation,
            engine_name=paragraph.engine_name,
            target_lang=paragraph.target_lang)

    def delete_paragraphs(self, paragraphs):
        self.delete([paragraph.id for paragraph in paragraphs])

    def ignore_paragraphs(self, paragraphs):
        self.ignore([paragraph.id for paragraph in paragraphs])


def get_cache(uid):
    config = get_config()
    return TranslationCache(uid, config.get('cache_enabled') or False)
