// Route definitions for React Router (v6).

import { createBrowserRouter } from 'react-router-dom';
import App from '@/entrypoints/App';
import BibliotecariaPage from '@/entrypoints/pages/BibliotecariaPage';
import RoteirosPage from '@/entrypoints/pages/RoteirosPage';
import RoteiroDetalhePage from '@/entrypoints/pages/RoteiroDetalhePage';
import EstudioPage from '@/entrypoints/pages/EstudioPage';
import NotFoundPage from '@/entrypoints/pages/NotFoundPage';

export const router = createBrowserRouter([
  {
    path: '/',
    Component: App,
    children: [
      { index: true, element: null },
      { path: 'bibliotecaria', Component: BibliotecariaPage },
      { path: 'bibliotecaria/obras', Component: BibliotecariaPage },
      { path: 'roteiros', Component: RoteirosPage },
      { path: 'roteiros/:id', Component: RoteiroDetalhePage },
      { path: 'roteiros/:roteiroId/estudio/:unidadeId', Component: EstudioPage },
      { path: 'roteiros/:roteiroId/estudio/corrente', Component: EstudioPage },
      { path: '*', Component: NotFoundPage },
    ],
  },
]);
