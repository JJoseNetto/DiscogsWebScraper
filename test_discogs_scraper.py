"""
Testes unitários para o Discogs Scraper
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import json
import os
from discogs_scraper import Artist, Album, Track 


class TestDataClasses(unittest.TestCase):
    """Testes das dataclasses"""
    
    def test_track_creation(self):
        """Testa criação de Track"""
        track = Track(
            track_number="1",
            track_name="Test Track",
            duration="3:45",
            track_id="test123"
        )
        self.assertEqual(track.track_number, "1")
        self.assertEqual(track.track_name, "Test Track")
        self.assertEqual(track.duration, "3:45")
    
    def test_album_creation(self):
        """Testa criação de Album"""
        album = Album(
            album_id="album123",
            album_name="Test Album",
            release_year="2020",
            label="Test Label",
            styles=["Jazz", "Bebop"],
            tracks=[]
        )
        self.assertEqual(album.album_name, "Test Album")
        self.assertEqual(len(album.styles), 2)
    
    def test_artist_creation(self):
        """Testa criação de Artist"""
        artist = Artist(
            artist_id="artist123",
            artist_name="Test Artist",
            genre="Jazz",
            members=["Member 1"],
            sites=["http://example.com"],
            albums=[]
        )
        self.assertEqual(artist.artist_name, "Test Artist")
        self.assertEqual(artist.genre, "Jazz")


class TestDiscogsScraper(unittest.TestCase):
    """Testes do scraper"""
    
    @patch('discogs_scraper.DiscogsScraper._verify_authentication')
    def test_generate_id(self, mock_verify):
        """Testa geração de IDs únicos"""
        from discogs_scraper import DiscogsScraper
        
        mock_verify.return_value = None
        scraper = DiscogsScraper(token="test_token")
        
        id1 = scraper._generate_id("artist", "album")
        id2 = scraper._generate_id("artist", "album")
        id3 = scraper._generate_id("artist", "different")

        self.assertEqual(id1, id2)
        self.assertNotEqual(id1, id3)
        self.assertEqual(len(id1), 16)
    
    @patch('discogs_scraper.DiscogsScraper._verify_authentication')
    def test_id_consistency(self, mock_verify):
        """Testa consistência dos IDs"""
        from discogs_scraper import DiscogsScraper
        
        mock_verify.return_value = None
        scraper = DiscogsScraper(token="test_token")
        
        id1 = scraper._generate_id("Miles Davis", "Jazz")
        id2 = scraper._generate_id("Miles Davis", "Jazz")
        
        self.assertEqual(id1, id2)
    
    def test_deduplication_members(self):
        """Testa deduplicação de membros"""
        members = ["John", "Paul", "John", "George"]
        unique = list(set(members))
        
        self.assertEqual(len(unique), 3)
        self.assertIn("John", unique)
    
    def test_deduplication_styles(self):
        """Testa deduplicação de estilos"""
        styles = ["Jazz", "Bebop", "Jazz", "Swing"]
        unique = list(set(styles))
        
        self.assertEqual(len(unique), 3)
    
    def test_json_serialization(self):
        """Testa serialização JSON"""
        track = Track("1", "Test", "3:00", "id123")
        track_dict = track.__dict__
        
        json_str = json.dumps(track_dict)
        self.assertIsInstance(json_str, str)
        
        loaded = json.loads(json_str)
        self.assertEqual(loaded['track_name'], "Test")
    
    @patch('discogs_scraper.DiscogsScraper._verify_authentication')
    def test_export_to_jsonl(self, mock_verify):
        """Testa exportação JSONL"""
        from discogs_scraper import DiscogsScraper
        
        mock_verify.return_value = None
        scraper = DiscogsScraper(token="test_token")
        
        track = Track("1", "Test Track", "3:45", "track123")
        album = Album("album123", "Test Album", "2020", "Label", ["Jazz"], [track.__dict__])
        artist = Artist("artist123", "Test Artist", "Jazz", [], [], [album.__dict__])
        
        scraper.collected_data = [artist]
        
        test_file = "test_output.jsonl"
        scraper.export_to_jsonl(test_file)
        
        self.assertTrue(os.path.exists(test_file))
        
        with open(test_file, 'r', encoding='utf-8') as f:
            line = f.readline()
            data = json.loads(line)
            
            self.assertEqual(data['artist_name'], "Test Artist")
            self.assertEqual(data['genre'], "Jazz")
        
        os.remove(test_file)


class TestEdgeCases(unittest.TestCase):
    """Testes de casos extremos"""
    
    def test_missing_duration(self):
        """Testa faixa sem duração"""
        track = Track("1", "Test Track", None, "id123")
        self.assertIsNone(track.duration)
    
    def test_empty_members_list(self):
        """Testa artista sem membros"""
        artist = Artist("id", "Solo Artist", "Jazz", [], [], [])
        self.assertEqual(len(artist.members), 0)
    
    def test_empty_sites_list(self):
        """Testa artista sem sites"""
        artist = Artist("id", "Artist", "Jazz", [], [], [])
        self.assertEqual(len(artist.sites), 0)
    
    @patch('discogs_scraper.DiscogsScraper._verify_authentication')
    def test_special_characters_in_names(self, mock_verify):
        """Testa nomes com caracteres especiais"""
        from discogs_scraper import DiscogsScraper
        
        mock_verify.return_value = None
        scraper = DiscogsScraper(token="test_token")
        
        names = [
            "Artist's Name",
            "Artist & The Band",
            "Artista Brasileiro",
            "アーティスト"
        ]
        
        for name in names:
            artist_id = scraper._generate_id(name, "genre")
            self.assertEqual(len(artist_id), 16)


class TestDataStructure(unittest.TestCase):
    """Testes da estrutura de dados"""
    
    def test_album_with_tracks(self):
        """Testa álbum com múltiplas faixas"""
        tracks = [
            {"track_number": "1", "track_name": "Track 1", "duration": "3:00", "track_id": "id1"},
            {"track_number": "2", "track_name": "Track 2", "duration": "4:00", "track_id": "id2"}
        ]
        
        album = Album("id", "Album", "2020", "Label", ["Jazz"], tracks)
        self.assertEqual(len(album.tracks), 2)
    
    def test_artist_with_albums(self):
        """Testa artista com múltiplos álbuns"""
        albums = [
            {"album_id": "id1", "album_name": "Album 1", "release_year": "2020", 
             "label": "Label", "styles": ["Jazz"], "tracks": []},
            {"album_id": "id2", "album_name": "Album 2", "release_year": "2021", 
             "label": "Label", "styles": ["Bebop"], "tracks": []}
        ]
        
        artist = Artist("id", "Artist", "Jazz", [], [], albums)
        self.assertEqual(len(artist.albums), 2)


def run_tests():
    """Executa todos os testes"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestDataClasses))
    suite.addTests(loader.loadTestsFromTestCase(TestDiscogsScraper))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestDataStructure))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)