import { get, post, put, del } from './request';
import { Sample, SampleCreate, SampleUpdate, SampleListResponse, SampleMessageParseResult } from '@/types';

export const sampleApi = {
  getSamples: (params?: { page?: number; page_size?: number; voyage_id?: number; sample_type?: string; status?: string }) =>
    get<SampleListResponse>('/samples', params),

  getSample: (id: number) =>
    get<Sample>(`/samples/${id}`),

  createSample: (data: SampleCreate) =>
    post<Sample>('/samples', data),

  updateSample: (id: number, data: SampleUpdate) =>
    put<Sample>(`/samples/${id}`, data),

  deleteSample: (id: number) =>
    del(`/samples/${id}`),

  parseSampleMessage: (message: string) =>
    post<SampleMessageParseResult>('/samples/parse-message', { message }),
};

export default sampleApi;
