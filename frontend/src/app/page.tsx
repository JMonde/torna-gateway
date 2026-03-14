import { redirect } from 'next/navigation';
import { cookies } from 'next/headers';
import { api } from '@/lib/api';

export default async function HomePage() {
  const cookieStore = cookies();
  const accessToken = cookieStore.get('access_token');

  if (accessToken) {
    redirect('/dashboard');
  }

  redirect('/login');
}
