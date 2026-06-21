import { get, post, put } from './request';
import {
  InspectionImage,
  InspectionTask,
  InspectionTaskCreate,
  InspectionReviewData,
  InspectionImageListResponse,
  InspectionTaskListResponse,
  UploadResult,
} from '@/types';

export const inspectionApi = {
  getImages: (params?: { page?: number; page_size?: number; sample_id?: number; image_type?: string }) =>
    get<InspectionImageListResponse>('/inspection/images', params),

  getImage: (id: number) =>
    get<InspectionImage>(`/inspection/images/${id}`),

  uploadImage: (sampleId: number, formData: FormData) =>
    post<UploadResult>(`/inspection/images/upload/${sampleId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  getTasks: (params?: { page?: number; page_size?: number; sample_id?: number; status?: string; task_type?: string }) =>
    get<InspectionTaskListResponse>('/inspection/tasks', params),

  getTask: (id: number) =>
    get<InspectionTask>(`/inspection/tasks/${id}`),

  createTask: (data: InspectionTaskCreate) =>
    post<InspectionTask>('/inspection/tasks', data),

  reviewTask: (id: number, data: InspectionReviewData) =>
    put<InspectionTask>(`/inspection/tasks/${id}/review`, data),
};

export default inspectionApi;
