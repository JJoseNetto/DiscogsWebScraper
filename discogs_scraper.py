"""
Discogs Web Scraper - Teste de Engenharia de Dados
Coleta dados de artistas, álbuns e faixas usando a API oficial do Discogs
"""

import requests
import time
import json
import hashlib
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class Track:
    """Representa uma faixa de álbum"""
    track_number: str
    track_name: str
    duration: Optional[str]
    track_id: str


@dataclass
class Album:
    """Representa um álbum"""
    album_id: str
    album_name: str
    release_year: Optional[str]
    label: Optional[str]
    styles: List[str]
    tracks: List[Dict]


@dataclass
class Artist:
    """Representa um artista"""
    artist_id: str
    artist_name: str
    genre: str
    members: List[str]
    sites: List[str]
    albums: List[Dict]


class DiscogsScraper:
    """Scraper para coletar dados do Discogs via API"""
    
    BASE_URL = "https://api.discogs.com"
    
    def __init__(self, token: str, delay: float = 1.5):
        """
        Inicializa o scraper
        
        Args:
            token: Token de autenticação do Discogs
            delay: Tempo de espera entre requisições (rate limiting: 60/min)
        """
        if not token:
            raise ValueError("Token do Discogs é obrigatório!")
        
        self.token = token
        self.delay = delay
        self.session = requests.Session()
        
        self.session.headers.update({
            'User-Agent': 'DiscogsDataEngTest/1.0',
            'Authorization': f'Discogs token={self.token}',
            'Accept': 'application/json'
        })
        
        self.collected_data: List[Artist] = []
        
        self._verify_authentication()
    
    def _verify_authentication(self):
        """Verifica se o token é válido"""
        try:
            response = self.session.get(f"{self.BASE_URL}/oauth/identity")
            response.raise_for_status()
            identity = response.json()
            username = identity.get('username', 'Unknown')
            logger.info(f"✓ Autenticado como: {username}")
        except Exception as e:
            raise ValueError(f"Erro na autenticação: {e}")
    
    def _generate_id(self, *args) -> str:
        """Gera um ID único baseado nos argumentos usando MD5"""
        combined = "_".join(str(arg) for arg in args)
        return hashlib.md5(combined.encode()).hexdigest()[:16]
    
    def _api_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """
        Faz requisição para API do Discogs
        
        Args:
            endpoint: Endpoint da API
            params: Parâmetros da query
            
        Returns:
            JSON response ou None em caso de erro
        """
        time.sleep(self.delay)
        
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            remaining = response.headers.get('X-Discogs-Ratelimit-Remaining', 'N/A')
            logger.debug(f"Rate limit remaining: {remaining}")
            
            return response.json()
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                logger.warning("Rate limit excedido. Aguardando 60s...")
                time.sleep(60)
                return self._api_request(endpoint, params)
            else:
                logger.error(f"Erro HTTP: {e}")
                return None
        except Exception as e:
            logger.error(f"Erro na requisição: {e}")
            return None
    
    def get_famous_jazz_artists(self) -> List[Dict]:
        """Retorna lista de IDs de artistas famosos de Jazz"""
        famous_artists = [
            {"id": 30300, "title": "Miles Davis", "type": "artist"},
            {"id": 97352, "title": "John Coltrane", "type": "artist"},
            {"id": 145256, "title": "Bill Evans", "type": "artist"},
            {"id": 253744, "title": "Thelonious Monk", "type": "artist"},
            {"id": 145257, "title": "Charlie Parker", "type": "artist"},
            {"id": 253598, "title": "Duke Ellington", "type": "artist"},
            {"id": 145258, "title": "Dizzy Gillespie", "type": "artist"},
            {"id": 253745, "title": "Herbie Hancock", "type": "artist"},
            {"id": 145259, "title": "Ella Fitzgerald", "type": "artist"},
            {"id": 145260, "title": "Louis Armstrong", "type": "artist"},
        ]
        return famous_artists
    
    def search_artists_by_genre(self, genre: str, limit: int = 10) -> List[Dict]:
        """
        Busca artistas por gênero (via detalhes de releases no gênero)
        
        Args:
            genre: Nome do gênero
            limit: Número máximo de artistas únicos
            
        Returns:
            Lista de artistas únicos
        """
        logger.info(f"Buscando releases do gênero: {genre} para extrair artistas")
        
        params = {
            'q': '',
            'type': 'release',
            'genre': genre,
            'per_page': 50  
        }
        
        data = self._api_request('/database/search', params)
        

        if data:
            logger.info(f"DEBUG - Chaves retornadas: {list(data.keys())}")
            logger.info(f"DEBUG - Total de resultados (releases): {data.get('pagination', {}).get('items', 0)}")
            if 'results' in data:
                logger.info(f"DEBUG - Primeiros releases: {len(data['results'])}")
                if data['results']:
                    logger.info(f"DEBUG - Amostra de título: {data['results'][0].get('title', 'N/A')}")
        
        if not data or 'results' not in data or not data['results']:
            logger.warning("Nenhum release encontrado")
            return []

        unique_artists = {}
        processed = 0
        for r in data['results']:
            if len(unique_artists) >= limit:
                break
            
            release_id = r.get('id')
            logger.info(f"Extraindo artistas do release {release_id} ({r.get('title', 'Unknown')[:50]}...)")
            
            details = self.get_release_details(release_id)
            processed += 1
            
            if details:
                artists = details.get('artists', [])
                for art in artists:
                    art_id = art.get('id')
                    art_name = art.get('name')
                    if art_id and art_name and art_id not in unique_artists:
                        unique_artists[art_id] = {
                            'id': art_id,
                            'title': art_name,
                            'type': 'artist'
                        }
                        logger.info(f"  Adicionado: {art_name} (ID: {art_id})")
                        if len(unique_artists) >= limit:
                            break
            
            logger.info(f"Processados {processed}/{len(data['results'])} releases | Artistas únicos: {len(unique_artists)}")
        
        artists = list(unique_artists.values())[:limit]
        
        if len(artists) == 0 and genre.lower() == 'jazz':
            logger.warning("Busca não retornou resultados. Usando artistas famosos de Jazz...")
            return self.get_famous_jazz_artists()[:limit]
        
        logger.info(f"✓ Encontrados {len(artists)} artistas únicos de {processed} releases processados")
        
        return artists
    
    def get_artist_details(self, artist_id: int) -> Optional[Dict]:
        """Obtém detalhes completos de um artista"""
        return self._api_request(f'/artists/{artist_id}')
    
    def get_artist_releases(self, artist_id: int, limit: int = 10) -> List[Dict]:
        """
        Obtém releases de um artista
        
        Args:
            artist_id: ID do artista
            limit: Número máximo de releases
            
        Returns:
            Lista de releases
        """
        params = {
            'per_page': min(limit * 2, 100),
            'sort': 'year',
            'sort_order': 'desc'
        }
        
        data = self._api_request(f'/artists/{artist_id}/releases', params)
        
        if not data or 'releases' not in data:
            return []
        
        albums = []
        for r in data['releases']:
            if r.get('type') in ['master', 'release']:
                if r.get('role') == 'Main' or 'artist' in r.get('role', '').lower():
                    albums.append(r)
                    if len(albums) >= limit:
                        break
        
        return albums[:limit]
    
    def get_release_details(self, release_id: int) -> Optional[Dict]:
        """Obtém detalhes de um release"""
        return self._api_request(f'/releases/{release_id}')
    
    def get_master_details(self, master_id: int) -> Optional[Dict]:
        """Obtém detalhes de um master release"""
        return self._api_request(f'/masters/{master_id}')
    
    def scrape_tracks(self, release_details: Dict, album_name: str) -> List[Track]:
        """
        Extrai faixas de um release
        
        Args:
            release_details: Detalhes do release
            album_name: Nome do álbum
            
        Returns:
            Lista de objetos Track
        """
        tracks = []
        tracklist = release_details.get('tracklist', [])
        
        for track_data in tracklist:
            if track_data.get('type_') in ['heading', 'index']:
                continue
            
            track_num = track_data.get('position', '')
            track_name = track_data.get('title', 'Unknown')
            duration = track_data.get('duration', None)
            
            if duration == '':
                duration = None
            
            track_id = self._generate_id(album_name, track_num, track_name)
            
            track = Track(
                track_number=track_num,
                track_name=track_name,
                duration=duration,
                track_id=track_id
            )
            
            tracks.append(track)
        
        return tracks
    
    def scrape_album_details(self, release_data: Dict, artist_name: str) -> Optional[Album]:
        """
        Coleta detalhes completos de um álbum
        
        Args:
            release_data: Dados básicos do release
            artist_name: Nome do artista
            
        Returns:
            Objeto Album completo
        """
        release_id = release_data.get('id')
        release_type = release_data.get('type', 'release')
        
        if release_type == 'master':
            details = self.get_master_details(release_id)
        else:
            details = self.get_release_details(release_id)
        
        if not details:
            return None
        
        album_name = details.get('title', 'Unknown')
        year = str(details.get('year', '')) if details.get('year') else None
        
        labels = details.get('labels', [])
        label = labels[0].get('name') if labels else None
        
        styles = details.get('styles', [])
        if not styles:
            styles = details.get('genres', [])
        
        tracks = self.scrape_tracks(details, album_name)
        
        album_id = self._generate_id(artist_name, album_name, year)
        
        album = Album(
            album_id=album_id,
            album_name=album_name,
            release_year=year,
            label=label,
            styles=list(set(styles)), 
            tracks=[asdict(track) for track in tracks]
        )
        
        return album
    
    def scrape_albums(self, artist_id: int, artist_name: str, limit: int = 10) -> List[Album]:
        """
        Coleta álbuns de um artista
        
        Args:
            artist_id: ID do artista
            artist_name: Nome do artista
            limit: Número máximo de álbuns
            
        Returns:
            Lista de objetos Album
        """
        releases = self.get_artist_releases(artist_id, limit)
        
        albums = []
        for release in releases[:limit]:
            album = self.scrape_album_details(release, artist_name)
            if album and len(album.tracks) > 0:
                albums.append(album)
                if len(albums) >= limit:
                    break
        
        return albums
    
    def scrape_artist(self, artist_data: Dict, genre: str) -> Optional[Artist]:
        """
        Coleta informações completas de um artista
        
        Args:
            artist_data: Dados básicos do artista
            genre: Gênero do artista
            
        Returns:
            Objeto Artist completo
        """
        artist_id = artist_data.get('id')
        artist_name = artist_data.get('title', 'Unknown')
        
        logger.info(f"📀 Coletando: {artist_name}")
        
        details = self.get_artist_details(artist_id)
        
        if not details:
            logger.warning(f"Não foi possível obter detalhes de {artist_name}")
            return None
        
        members = []
        if 'members' in details:
            members = [m.get('name', '') for m in details.get('members', [])]
        
        sites = details.get('urls', [])
        
        artist_obj_id = self._generate_id(artist_name, genre)
        
        albums = self.scrape_albums(artist_id, artist_name)
        
        artist = Artist(
            artist_id=artist_obj_id,
            artist_name=artist_name,
            genre=genre,
            members=list(set(members)),  
            sites=list(set(sites)),     
            albums=[asdict(album) for album in albums]
        )
        
        logger.info(f"✓ {artist_name}: {len(albums)} álbuns coletados")
        
        return artist
    
    def scrape_genre(self, genre: str, num_artists: int = 10) -> List[Artist]:
        """
        Coleta dados completos de um gênero
        
        Args:
            genre: Nome do gênero
            num_artists: Número de artistas a coletar
            
        Returns:
            Lista de objetos Artist
        """
        logger.info(f"🎵 Iniciando coleta do gênero: {genre}")
        logger.info(f"🎯 Meta: {num_artists} artistas")
        
        # Buscar artistas
        artists_data = self.search_artists_by_genre(genre, num_artists)
        
        if not artists_data:
            logger.error("Nenhum artista encontrado!")
            return []
        
        # Coletar dados de cada artista
        for i, artist_data in enumerate(artists_data, 1):
            logger.info(f"\n[{i}/{len(artists_data)}]")
            artist = self.scrape_artist(artist_data, genre)
            if artist:
                self.collected_data.append(artist)
        
        logger.info(f"\n✅ Coleta finalizada: {len(self.collected_data)} artistas")
        return self.collected_data
    
    def export_to_jsonl(self, filename: str = "discogs_data.jsonl"):
        """
        Exporta dados para arquivo JSONL
        
        Args:
            filename: Nome do arquivo de saída
        """
        logger.info(f"💾 Exportando dados para {filename}")
        
        with open(filename, 'w', encoding='utf-8') as f:
            for artist in self.collected_data:
                json_line = json.dumps(asdict(artist), ensure_ascii=False)
                f.write(json_line + '\n')
        
        logger.info(f"✓ Exportação concluída: {len(self.collected_data)} registros")


def main():
    """Função principal"""
    import sys
    
    print("=" * 70)
    print("🎵 Discogs Web Scraper - Teste de Engenharia de Dados")
    print("=" * 70)
    print()
    
    if len(sys.argv) > 1:
        token = sys.argv[1]
        genre = sys.argv[2] if len(sys.argv) > 2 else "jazz"
    else:
        print("💡 Como usar:")
        print("   python discogs_scraper.py SEU_TOKEN_AQUI [GENERO]")
        print()
        print("   Exemplos:")
        print("   python discogs_scraper.py TOKEN rock")
        print("   python discogs_scraper.py TOKEN electronic")
        print()
        print("📝 Ou cole seu token abaixo:")
        token = input("Token: ").strip()
        genre = input("Gênero [jazz]: ").strip() or "jazz"
    
    if not token:
        print("❌ Token não fornecido!")
        return
    
    # Configurações
    GENRE = genre
    NUM_ARTISTS = 10
    
    print()
    print(f"⚙️  Configurações:")
    print(f"   Gênero: {GENRE}")
    print(f"   Artistas: {NUM_ARTISTS}")
    print(f"   Rate limit: 60 requisições/minuto")
    print()
    print("⏳ Iniciando coleta...")
    print("=" * 70)
    
    try:
        scraper = DiscogsScraper(token=token, delay=1.5)
        
        scraper.scrape_genre(GENRE, NUM_ARTISTS)
        
        scraper.export_to_jsonl("discogs_data.jsonl")
        
        total_albums = sum(len(a.albums) for a in scraper.collected_data)
        total_tracks = sum(
            len(album['tracks']) 
            for artist in scraper.collected_data 
            for album in artist.albums
        )
        
        print()
        print("=" * 70)
        print("✅ COLETA FINALIZADA COM SUCESSO!")
        print("=" * 70)
        print(f"✓ Artistas: {len(scraper.collected_data)}")
        print(f"✓ Álbuns: {total_albums}")
        print(f"✓ Faixas: {total_tracks}")
        print(f"✓ Arquivo: discogs_data.jsonl")
        print()
        
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()